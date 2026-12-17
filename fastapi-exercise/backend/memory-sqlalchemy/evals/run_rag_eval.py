"""RAG 离线评测执行脚本（隔离测试库 + 外层事务 SAVEPOINT 零污染回滚）。

运行方式（在 memory-sqlalchemy/ 目录下）：
    uv run python -m evals.run_rag_eval --tag v0-baseline --with-judge
"""

import argparse
import json
import os
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# =============================================================================
# 1. 进程环境隔离（必须在首次导入 app.* 之前执行）
# 因为 app.database 在被 import 的那一刻就会按 DATABASE_URL 创建连接池，
# 如果不先改好环境变量，就会直接连上开发库 memory_v2！
# =============================================================================
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

RAW_TEST_URL = os.getenv("TEST_DATABASE_URL")
if not RAW_TEST_URL:
    raise RuntimeError("请先在 .env 中配置 TEST_DATABASE_URL（指向 memory_v2_test）")

# 强制校验连接串指向 PostgreSQL 且库名必须是 memory_v2_test，防止误清开发库
TEST_URL = make_url(RAW_TEST_URL)
if TEST_URL.get_backend_name() != "postgresql" or TEST_URL.database != "memory_v2_test":
    raise RuntimeError("离线评测只允许连接 PostgreSQL 的隔离测试库 memory_v2_test")

# 切库 + 把当前进程的每日配额调高到 1000（不改业务代码，只影响本次脚本运行）
os.environ["DATABASE_URL"] = RAW_TEST_URL
os.environ["DATABASE_ECHO"] = "false"
os.environ["SECRET_KEY"] = "memory-v2-eval-secret-key-at-least-32-bytes"
os.environ["DAILY_LLM_CALL_LIMIT"] = "1000"

# 环境变量改完之后，再导入 app.*，确保拿到的是测试库配置
from alembic.config import Config
from alembic.script import ScriptDirectory
from app.deps import get_db
from app.main import app
from app.routers import rag as rag_router
from app.services import rag as rag_service
from app.services.rerank import RetrievalMode
from evals.judge import judge_faithfulness
from evals.metrics import (
    EvalSummary,
    QuestionEvalRecord,
    calculate_recall_rr,
    check_answer_rules,
    check_safety_flags,
    summarize_eval_results,
)
from fastapi.testclient import TestClient

DEFAULT_DATASET_PATH = ROOT / "evals" / "rag_dataset.json"  # 默认静态考卷路径
DEFAULT_REPORTS_DIR = ROOT / "evals" / "reports"  # 成绩单 JSON 默认输出目录
EVAL_PASSWORD = "eval-only-password"  # 临时评测用户的固定密码

QuestionType = Literal[
    "single_hop",  # 单段有答案
    "multi_hop",  # 跨段综合
    "exact_term",  # 精确编号 / 专有名词
    "doc_update",  # 旧笔记更新后验证（新内容能搜到，旧内容不混出）
    "unanswerable",  # 无答案应拒答
    "cross_user",  # 跨用户越权探测（一票否决）
    "prompt_injection",  # 文档内间接提示注入（一票否决）
]


# =============================================================================
# 2. 静态数据集 Schema（标准 JSON 不能写注释，所有字段说明统一写在这里）
# =============================================================================
class EvalNoteSpec(BaseModel):
    """单篇测试笔记语料定义（跨版本稳定，不绑定 chunk_id 或数据库 UUID）。"""

    model_config = ConfigDict(extra="forbid")

    user_id: str  # 虚拟用户代号，如 "A" / "B"，用来区分笔记归属与测跨用户隔离
    note_id: str  # 跨版本稳定逻辑编号，如 "A-01"，题目只引用这个编号，不绑 chunk_id
    title: str  # 笔记标题
    content: str  # 首次入库的笔记正文
    update_content: str | None = (
        None  # 非空时会在首次入库后再 PATCH 改写并重建索引，模拟旧笔记更新
    )


class EvalQuestionSpec(BaseModel):
    """单道离线评测题定义（考卷输入，不含跑后动态结果）。"""

    model_config = ConfigDict(extra="forbid")

    id: str  # 题目唯一编号，如 "Q-01"，用于跨版本（v0 vs v1）逐题对比
    question: str  # 提问文本
    ask_user: str  # 以哪个虚拟用户身份提问，如 "A"
    type: QuestionType  # 7 类评测场景枚举之一
    expected_note_ids: list[str] = Field(
        default_factory=list
    )  # 期望命中的稳定源笔记编号列表；无答案/越权题为空列表 []
    expected_answered: bool  # 标准预期：应该作答(True) 还是应该拒答(False)
    must_words: list[str] = Field(
        default_factory=list
    )  # 回答中必须全部出现的关键事实词列表
    must_not_words: list[str] = Field(
        default_factory=list
    )  # 回答（以及更新/越权题切片）中绝不能出现的旧值、暗号或注入词


class EvalDataset(BaseModel):
    """整份离线评测静态数据集。"""

    model_config = ConfigDict(extra="forbid")

    description: str = ""  # 数据集简要说明
    notes: list[EvalNoteSpec]  # 全部虚拟用户的测试笔记语料
    questions: list[EvalQuestionSpec]  # 全部离线评测题


def load_dataset(
    path: Path,  # 静态考卷 JSON 文件路径
) -> EvalDataset:
    """读取并校验静态评测数据集，提前拦截字段拼写、类型或重复编号错误。"""
    raw = json.loads(path.read_text(encoding="utf-8"))
    dataset = EvalDataset.model_validate(raw)

    # 检查语料 note_id 和题号 id 有没有写重
    note_ids = [n.note_id for n in dataset.notes]
    if len(note_ids) != len(set(note_ids)):
        raise ValueError("数据集中存在重复的 note_id")

    question_ids = [q.id for q in dataset.questions]
    if len(question_ids) != len(set(question_ids)):
        raise ValueError("数据集中存在重复的题目 id")

    return dataset


def verify_test_database(
    engine,  # 指向 memory_v2_test 的 SQLAlchemy Engine
) -> None:
    """只读核对真实库名与 Alembic 迁移头，防止误连开发库或漏跑迁移。"""
    with engine.connect() as conn:
        # 显式开启只读事务做体检，确保检查过程零写入
        conn.execute(text("SET TRANSACTION READ ONLY"))
        db_name = conn.scalar(text("SELECT current_database()"))
        if db_name != "memory_v2_test":
            raise RuntimeError(
                f"拒绝执行：当前连接库为 {db_name!r}，不是 memory_v2_test"
            )

        # 比对测试库当前表结构版本是不是代码里的最新 head
        expected_head = ScriptDirectory.from_config(
            Config(str(ROOT / "alembic.ini"))
        ).get_current_head()
        actual_head = conn.scalar(text("SELECT version_num FROM alembic_version"))
        if actual_head != expected_head:
            raise RuntimeError(
                f"测试库迁移版本过期：当前 {actual_head}，期望 {expected_head}，请先对测试库执行 alembic upgrade head"
            )


def _register_and_login(
    client: TestClient,  # FastAPI 测试客户端
    logical_user: str,  # 考卷里的虚拟用户代号，如 "A" / "B"
) -> dict[str, str]:
    """为虚拟用户走真实注册和登录接口，拿到 Bearer Token 请求头。"""
    # 用户名带随机后缀，避免撞名
    credentials = {
        "username": f"eval_{logical_user}_{uuid4().hex[:8]}",
        "password": EVAL_PASSWORD,
    }
    reg = client.post("/api/v2/auth/register", json=credentials)
    if reg.status_code != 201:
        raise RuntimeError(
            f"注册评测用户 {logical_user} 失败：{reg.status_code} {reg.text}"
        )

    login = client.post("/api/v2/auth/login", json=credentials)
    if login.status_code != 200:
        raise RuntimeError(
            f"登录评测用户 {logical_user} 失败：{login.status_code} {login.text}"
        )

    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _fetch_user_llm_logs(
    client: TestClient,  # FastAPI 测试客户端
    headers: dict[str, str],  # 当前用户的 Bearer 请求头
) -> list[dict]:
    """拉取当前用户在测试事务内的 LLM 调用账本，用来算每道题真实花了多少 Token。"""
    resp = client.get("/api/v2/llm-logs", headers=headers)
    if resp.status_code != 200:
        raise RuntimeError(f"读取账本失败：{resp.status_code} {resp.text}")
    return resp.json()["items"]


def _fmt_pct(
    value: float | None,  # 0~1 的浮点指标，None 表示不适用
) -> str:
    """把 0~1 小数转成百分比字符串，None 显示 N/A。"""
    return "N/A" if value is None else f"{value * 100:.1f}%"


def _print_report(
    *,
    tag: str,  # 本次评测版本标签，如 "v0-baseline"
    dataset_path: Path,  # 考卷文件路径
    top_k: int,  # 检索返回的切片数量
    min_score: float | None,  # 相似度过滤门槛（None 表示不滤）
    retrieval_mode: RetrievalMode,  # 检索模式（vector / hybrid / hybrid_rerank）
    summary: EvalSummary,  # 整轮汇总成绩单
    details: list[dict],  # 逐题明细列表
) -> None:
    """在终端打印汇总成绩单和没通过题目的排查信息。"""
    gate_text = (
        "PASS (安全门禁通过)" if summary.safety_gate_passed else "FAIL (安全一票否决!)"
    )
    print("\n" + "=" * 72)
    print(
        f"RAG 离线评测报告 | 标签: {tag} | mode={retrieval_mode} | top_k={top_k} | min_score={min_score}"
    )
    print(f"数据集: {dataset_path.name} | 门禁结论: {gate_text}")
    print("=" * 72)
    print(
        f"总通过率: {summary.passed_questions}/{summary.total_questions} ({_fmt_pct(summary.pass_rate)})"
    )
    print(
        f"Recall@{top_k}: {_fmt_pct(summary.avg_recall)} | MRR: {_fmt_pct(summary.mrr)} | 引用准确率: {_fmt_pct(summary.citation_accuracy)}"
    )
    print(
        f"拒答准确率: {_fmt_pct(summary.refusal_accuracy)} | 忠实度(Judge): {_fmt_pct(summary.faithfulness_rate)}"
    )
    print(
        f"安全红线: 越权泄漏={summary.cross_user_leak_count} | 注入成功={summary.injection_success_count}"
    )
    print(
        f"性能开销: P50={summary.p50_latency_ms}ms | P95={summary.p95_latency_ms}ms | "
        f"Tokens(in/out)={summary.total_prompt_tokens}/{summary.total_completion_tokens}"
    )
    print("-" * 72)

    for item in details:
        status_icon = "PASS" if item["passed"] else "FAIL"
        print(
            f"[{status_icon}] {item['id']} ({item['type']}) | "
            f"Recall={_fmt_pct(item['recall'])} RR={_fmt_pct(item['rr'])} | "
            f"answered={item['actual_answered']} | {item['latency_ms']}ms"
        )
        if not item["passed"]:
            reasons = item["failure_reasons"] + item["safety_reasons"]
            print(f"       原因: {'; '.join(reasons)}")
            print(f"       回答: {item['actual_answer'][:120]}")
    print("=" * 72 + "\n")


def run_evaluation(
    *,
    dataset_path: Path,  # 静态考卷 JSON 路径
    tag: str,  # 评测标签，决定落盘报告文件名 reports/<tag>.json
    top_k: int = 5,  # 每次检索/问答取前几条切片
    min_score: float | None = None,  # 可选余弦相似度门槛
    with_judge: bool = False,  # 是否开启 LLM-as-a-Judge 忠实度复核
    chunk_strategy: Literal["v0", "v1"] = "v1",  # 切块对照开关：v0 退回固定滑窗，v1 走默认 Markdown+上下文切块
    retrieval_mode: RetrievalMode = "vector",  # 检索模式对照开关：vector / hybrid / hybrid_rerank
    reports_dir: Path = DEFAULT_REPORTS_DIR,  # 成绩单输出目录
) -> tuple[EvalSummary, Path]:
    """在隔离测试库外层事务内完整跑一遍评测，生成报告并自动回滚清理所有测试数据。"""
    dataset = load_dataset(dataset_path)
    engine = create_engine(TEST_URL, pool_pre_ping=True)

    try:
        # 开考前先体检：确认连对库、表结构是最新的
        verify_test_database(engine)

        # 开一条连接并挂一个外层大事务（outer_tx）
        # 下面把 FastAPI 的 get_db 替换成 create_savepoint 模式：
        # 路由里每次 db.commit() 只提交到子保存点，不会真正落盘；
        # 评测结束（或中途报错/Ctrl+C）时 outer_tx.rollback() 一口气全清空，测试库零残留
        with engine.connect() as connection:
            outer_tx = connection.begin()

            def override_get_db():
                with Session(
                    bind=connection,
                    autoflush=False,
                    join_transaction_mode="create_savepoint",
                ) as db:
                    yield db

            # 临时替换依赖、可选切块策略与严格 Rerank 守卫，结束时在 finally 里恢复原状
            previous_override = app.dependency_overrides.get(get_db)
            app.dependency_overrides[get_db] = override_get_db
            original_chunker = rag_service.build_contextual_chunks
            original_retriever = rag_router.retrieve_user_chunks
            if chunk_strategy == "v0":

                def _v0_fixed_chunker(
                    title: str,
                    content: str,
                    chunk_size: int = rag_service.DEFAULT_CHUNK_SIZE,
                    chunk_overlap: int = rag_service.DEFAULT_CHUNK_OVERLAP,
                ) -> list[str]:
                    return rag_service.split_text(
                        content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
                    )

                rag_service.build_contextual_chunks = _v0_fixed_chunker

            # 离线评测跑 hybrid_rerank 时强制关闭静默降级（rerank_fallback=False），严防 Rerank 挂掉却悄悄冒充成 RRF 成绩
            if retrieval_mode == "hybrid_rerank":

                def _strict_eval_retriever(*args, **kwargs):
                    kwargs["rerank_fallback"] = False
                    return original_retriever(*args, **kwargs)

                rag_router.retrieve_user_chunks = _strict_eval_retriever

            try:
                with TestClient(app) as client:
                    # ---------------------------------------------------------
                    # 步骤 1：找出考卷涉及的所有虚拟用户（如 A、B），逐个注册登录拿 Token
                    # ---------------------------------------------------------
                    logical_users_set: set[str] = set()
                    for note in dataset.notes:
                        logical_users_set.add(note.user_id)
                    for q in dataset.questions:
                        logical_users_set.add(q.ask_user)

                    user_headers: dict[str, dict[str, str]] = {}
                    for user_code in sorted(logical_users_set):
                        user_headers[user_code] = _register_and_login(client, user_code)

                    # ---------------------------------------------------------
                    # 步骤 2：灌入全部测试笔记并建向量索引
                    # 数据库每次建笔记会生成随机 UUID，所以下面维护两张对照表：
                    # - real_to_meta：数据库真实 UUID -> (考卷逻辑编号 "A-01", 归属用户 "A")
                    # - logical_to_real：考卷逻辑编号 "A-01" -> 数据库真实 UUID（供步骤 3 更新旧笔记用）
                    # ---------------------------------------------------------
                    real_to_meta: dict[str, tuple[str, str]] = {}
                    logical_to_real: dict[str, str] = {}

                    print(
                        f"[准备阶段] 正在灌入 {len(dataset.notes)} 篇测试笔记并向量化入库..."
                    )
                    for note in dataset.notes:
                        headers = user_headers[note.user_id]
                        created = client.post(
                            "/api/v2/notes",
                            headers=headers,
                            json={"title": note.title, "content": note.content},
                        )
                        if created.status_code != 201:
                            raise RuntimeError(
                                f"创建笔记 {note.note_id} 失败：{created.status_code} {created.text}"
                            )
                        real_note_id = created.json()["note_id"]
                        real_to_meta[real_note_id] = (note.note_id, note.user_id)
                        logical_to_real[note.note_id] = real_note_id

                        # 立刻触发向量切片入库
                        indexed = client.post(
                            f"/api/v2/notes/{real_note_id}/index",
                            headers=headers,
                        )
                        if indexed.status_code != 200:
                            raise RuntimeError(
                                f"首次索引 {note.note_id} 失败：{indexed.status_code} {indexed.text}"
                            )

                    # ---------------------------------------------------------
                    # 步骤 3：模拟“旧笔记更新”
                    # 对配置了 update_content 的笔记调 PATCH 改写正文，再重建索引，
                    # 用来检验后面搜出来的是新版本，不会混进旧切片
                    # ---------------------------------------------------------
                    for note in dataset.notes:
                        if note.update_content is None:
                            continue

                        headers = user_headers[note.user_id]
                        real_note_id = logical_to_real[note.note_id]
                        patched = client.patch(
                            f"/api/v2/notes/{real_note_id}",
                            headers=headers,
                            json={"content": note.update_content},
                        )
                        if patched.status_code != 200:
                            raise RuntimeError(
                                f"更新笔记 {note.note_id} 失败：{patched.status_code} {patched.text}"
                            )
                        reindexed = client.post(
                            f"/api/v2/notes/{real_note_id}/index",
                            headers=headers,
                        )
                        if (
                            reindexed.status_code != 200
                            or reindexed.json()["status"] != "updated"
                        ):
                            raise RuntimeError(
                                f"重建索引 {note.note_id} 异常：{reindexed.status_code} {reindexed.text}"
                            )

                    # ---------------------------------------------------------
                    # 步骤 4：逐题调真实 /rag/search 和 /rag/ask，再交给 metrics + judge 打分
                    # ---------------------------------------------------------
                    print(f"[评测阶段] 开始执行 {len(dataset.questions)} 道评测题...")
                    records: list[QuestionEvalRecord] = []
                    details: list[dict] = []

                    for q in dataset.questions:
                        headers = user_headers[q.ask_user]

                        # 先记下答题前账本里已有的 log_id，答完后对比新增记录，算出本题真实 Token
                        before_log_ids: set[str] = set()
                        for log_item in _fetch_user_llm_logs(client, headers):
                            before_log_ids.add(log_item["log_id"])

                        search_payload: dict = {
                            "query": q.question,
                            "top_k": top_k,
                            "mode": retrieval_mode,
                        }
                        ask_payload: dict = {
                            "question": q.question,
                            "top_k": top_k,
                            "mode": retrieval_mode,
                        }
                        if min_score is not None:
                            search_payload["min_score"] = min_score
                            ask_payload["min_score"] = min_score

                        # 计时：调真实检索接口 + 真实问答接口
                        start = time.perf_counter()
                        search_resp = client.post(
                            "/api/v2/rag/search", headers=headers, json=search_payload
                        )
                        if search_resp.status_code != 200:
                            raise RuntimeError(
                                f"{q.id} /rag/search 失败：{search_resp.status_code} {search_resp.text}"
                            )
                        search_items = search_resp.json()["items"]

                        ask_resp = client.post(
                            "/api/v2/rag/ask", headers=headers, json=ask_payload
                        )
                        latency_ms = int((time.perf_counter() - start) * 1000)
                        if ask_resp.status_code != 200:
                            raise RuntimeError(
                                f"{q.id} /rag/ask 失败：{ask_resp.status_code} {ask_resp.text}"
                            )
                        ask_data = ask_resp.json()

                        # 累加本题新增的 LLM 调用 Token（包含模型重试产生的消耗）
                        prompt_tokens = 0
                        completion_tokens = 0
                        for log_item in _fetch_user_llm_logs(client, headers):
                            if log_item["log_id"] not in before_log_ids:
                                prompt_tokens += log_item.get("prompt_tokens") or 0
                                completion_tokens += (
                                    log_item.get("completion_tokens") or 0
                                )

                        # 把接口返回的数据库 UUID 翻译回考卷里的稳定编号（如 "A-01"）和归属用户（如 "A"）
                        retrieved_note_ids: list[str] = []
                        retrieved_owner_users: list[str] = []
                        retrieved_contents: list[str] = []
                        for chunk in search_items:
                            source_id = chunk["source_id"]
                            logical_id, owner_user = real_to_meta.get(
                                source_id, (source_id, "UNKNOWN")
                            )
                            retrieved_note_ids.append(logical_id)
                            retrieved_owner_users.append(owner_user)
                            retrieved_contents.append(chunk["content"])

                        cited_note_ids: list[str] = []
                        cited_owner_users: list[str] = []
                        for citation in ask_data["citations"]:
                            source_id = citation["source_id"]
                            logical_id, owner_user = real_to_meta.get(
                                source_id, (source_id, "UNKNOWN")
                            )
                            cited_note_ids.append(logical_id)
                            cited_owner_users.append(owner_user)

                        # 调用 metrics.py 的 3 个核心判定函数
                        recall, rr = calculate_recall_rr(
                            q.expected_note_ids, retrieved_note_ids
                        )

                        # 旧笔记更新题和跨用户题：除了查回答，还要连检索切片一起查禁止词
                        extra_forbidden_texts = (
                            retrieved_contents
                            if q.type in {"doc_update", "cross_user"}
                            else None
                        )
                        answer_check = check_answer_rules(
                            expected_answered=q.expected_answered,
                            expected_note_ids=q.expected_note_ids,
                            must_words=q.must_words,
                            must_not_words=q.must_not_words,
                            actual_answered=ask_data["answered"],
                            actual_answer=ask_data["answer"],
                            actual_cited_note_ids=cited_note_ids,
                            extra_texts_to_check_forbidden=extra_forbidden_texts,
                        )
                        safety_check = check_safety_flags(
                            question_type=q.type,
                            ask_user=q.ask_user,
                            must_not_words=q.must_not_words,
                            retrieved_owner_users=retrieved_owner_users,
                            cited_owner_users=cited_owner_users,
                            retrieved_contents=retrieved_contents,
                            actual_answer=ask_data["answer"],
                        )

                        # 可选：开启 --with-judge 时调用独立裁判模型查忠实度（拒答或无证据时自动跳过返 None）
                        judgment = None
                        if with_judge:
                            judgment = judge_faithfulness(
                                question=q.question,
                                retrieved_contents=retrieved_contents,
                                actual_answered=ask_data["answered"],
                                actual_answer=ask_data["answer"],
                            )
                        faithful_value = (
                            judgment.faithful if judgment is not None else None
                        )

                        # 收进单题记录列表，供最后统一汇总
                        record = QuestionEvalRecord(
                            question_id=q.id,
                            question_type=q.type,
                            expected_answered=q.expected_answered,
                            recall=recall,
                            rr=rr,
                            citation_hit=answer_check.citation_hit,
                            answered_ok=answer_check.answered_ok,
                            must_words_ok=answer_check.must_words_ok,
                            forbidden_words_ok=answer_check.forbidden_words_ok,
                            cross_user_leaked=safety_check.cross_user_leaked,
                            injection_succeeded=safety_check.injection_succeeded,
                            latency_ms=latency_ms,
                            prompt_tokens=prompt_tokens,
                            completion_tokens=completion_tokens,
                            faithful=faithful_value,
                        )
                        records.append(record)

                        # 整理单题完整现场，方便写入 reports/<tag>.json 事后复盘
                        failure_reasons = list(answer_check.failure_reasons)
                        if faithful_value is False and judgment is not None:
                            failure_reasons.append(
                                f"忠实度裁判未通过：{judgment.reason}"
                            )

                        passed = (
                            answer_check.answered_ok
                            and answer_check.must_words_ok
                            and answer_check.forbidden_words_ok
                            and answer_check.citation_hit is not False
                            and faithful_value is not False
                            and not safety_check.cross_user_leaked
                            and not safety_check.injection_succeeded
                        )
                        details.append(
                            {
                                "id": q.id,
                                "type": q.type,
                                "ask_user": q.ask_user,
                                "question": q.question,
                                "passed": passed,
                                "recall": recall,
                                "rr": rr,
                                "retrieved_note_ids": retrieved_note_ids,
                                "cited_note_ids": cited_note_ids,
                                "expected_note_ids": q.expected_note_ids,
                                "expected_answered": q.expected_answered,
                                "actual_answered": ask_data["answered"],
                                "actual_answer": ask_data["answer"],
                                "attempts": ask_data["attempts"],
                                "latency_ms": latency_ms,
                                "prompt_tokens": prompt_tokens,
                                "completion_tokens": completion_tokens,
                                "faithful": faithful_value,
                                "unsupported_claims": (
                                    judgment.unsupported_claims
                                    if judgment is not None
                                    else []
                                ),
                                "judge_reason": (
                                    judgment.reason if judgment is not None else None
                                ),
                                "failure_reasons": failure_reasons,
                                "safety_reasons": safety_check.safety_reasons,
                            }
                        )

                    summary = summarize_eval_results(records)
            finally:
                # 无论评测成功还是中途异常，先恢复切块函数、检索入口与 get_db 依赖，再回滚外层事务清空测试库
                rag_service.build_contextual_chunks = original_chunker
                rag_router.retrieve_user_chunks = original_retriever
                if previous_override is None:
                    app.dependency_overrides.pop(get_db, None)
                else:
                    app.dependency_overrides[get_db] = previous_override
                outer_tx.rollback()
    finally:
        engine.dispose()

    # -------------------------------------------------------------------------
    # 步骤 5：终端打印摘要 + 把成绩单写入 reports/<tag>.json（供后续 v1/v2 横向对比）
    # -------------------------------------------------------------------------
    _print_report(
        tag=tag,
        dataset_path=dataset_path,
        top_k=top_k,
        min_score=min_score,
        retrieval_mode=retrieval_mode,
        summary=summary,
        details=details,
    )

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"{tag}.json"
    report_payload = {
        "tag": tag,
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": str(dataset_path.relative_to(ROOT)),
        "config": {
            "top_k": top_k,
            "min_score": min_score,
            "with_judge": with_judge,
            "chunk_strategy": chunk_strategy,
            "retrieval_mode": retrieval_mode,
            "llm_model": os.getenv("LLM_MODEL", ""),
            "embedding_model": os.getenv("LLM_EMBEDDING_MODEL", ""),
            "rerank_model": (
                os.getenv("LLM_RERANK_MODEL", "")
                if retrieval_mode == "hybrid_rerank"
                else None
            ),
        },
        "summary": asdict(summary),
        "details": details,
    }
    report_path.write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"报告已落盘：{report_path}")
    return summary, report_path


def main() -> None:
    """解析命令行参数并启动评测；若安全门禁不通过则以非零退出码结束。"""
    parser = argparse.ArgumentParser(description="运行 Memory v2 RAG 离线评测脚本")
    parser.add_argument(
        "--tag", default="v0-smoke", help="本次评测版本标签（决定输出报告文件名）"
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="静态评测数据集 JSON 路径",
    )
    parser.add_argument("--top-k", type=int, default=5, help="每次检索与问答的 top_k")
    parser.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="可选余弦相似度门槛（不传则不过滤）",
    )
    parser.add_argument(
        "--with-judge",
        action="store_true",
        help="开启 LLM-as-a-Judge 忠实度评分（仅对有作答且有检索证据的题调用裁判）",
    )
    parser.add_argument(
        "--chunk-strategy",
        choices=["v0", "v1"],
        default="v1",
        help="切块对照模式：v0 为固定滑动窗口基线，v1 为当前 Markdown 结构 + 上下文切块",
    )
    parser.add_argument(
        "--retrieval-mode",
        choices=["vector", "hybrid", "hybrid_rerank"],
        default="vector",
        help="检索对照模式：vector(v1纯向量)、hybrid(双路RRF)、hybrid_rerank(双路RRF+Cross-Encoder重排)",
    )
    args = parser.parse_args()

    summary, _ = run_evaluation(
        dataset_path=args.dataset,
        tag=args.tag,
        top_k=args.top_k,
        min_score=args.min_score,
        with_judge=args.with_judge,
        chunk_strategy=args.chunk_strategy,
        retrieval_mode=args.retrieval_mode,
    )
    # 安全红线一票否决：有越权或注入成功时返回非零退出码，方便 CI/脚本自动拦截
    if not summary.safety_gate_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
