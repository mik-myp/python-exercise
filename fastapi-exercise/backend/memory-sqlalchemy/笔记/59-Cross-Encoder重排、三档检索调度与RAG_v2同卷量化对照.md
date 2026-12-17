# Memory v2 · 59：Cross-Encoder 重排、三档检索调度与 RAG v2 同卷量化对照

最近更新：2026-12-17

补齐双路 RRF 混合检索后，精确工单号 `Q-20` 立刻跃升第 1；但当问句里混入多个通用词（如“排查”“扩容”）时，RRF 盲融反而会把噪声切片推到首位。本篇讲清 Cross-Encoder 重排的底层原理、`/rerank` 协议调用与降级开关设计、三档统一检索编排，并用同一套 40 题考卷量化对比 `v0 → v1 → v2a (hybrid) → v2b (hybrid_rerank)` 的真实收益与代价。

---

## 1. Cross-Encoder vs Bi-Encoder：为什么重排更准却更慢？

理解两阶段检索漏斗，只需记住这两种模型结构的本质区别：

| 对比维度 | Bi-Encoder（双塔向量模型，如 `bge-m3`） | Cross-Encoder（交叉重排模型，如 `bge-reranker-v2-m3`） |
| :--- | :--- | :--- |
| **输入方式** | 问题与切片**各自独立**编码成 1024 维向量 | 把 `[问题, 切片正文]` **拼成一对**同时喂给模型 |
| **直觉类比** | 相亲前各自填一份档案表，最后比对分数 | 面对面面试，逐字逐句互相核对细节 |
| **能否提前存库** | **可以**：入库时算好向量存 `pgvector`，在线只算 1 次问题向量 | **不能**：不知道用户会问什么，每次必须在线逐条现算 |
| **精度与速度** | 毫秒级极快，但问题和切片没见过面，细粒度排序粗糙 | 全词交叉注意力极其精准，但算力与网络延迟高得多 |
| **在漏斗中的位置** | 第一阶段粗排（从数千上万条中秒筛前 20 条） | 第二阶段精排（只对粗排捞出的 15～30 条打分排座次） |

如果直接把知识库里 5000 条切片全塞给 Cross-Encoder，延迟和费用都会原地爆炸；因此现代 RAG 统一采用**“上宽下窄两阶段漏斗”**：向量 + 全文 + RRF 先廉价捞出 15～30 条复试池，再交给 Cross-Encoder 挑出最终 Top-5。

---

## 2. `/rerank` 协议与三档统一入口：[app/services/rerank.py](../app/services/rerank.py)

OpenAI 官方 Python SDK 并未内置 `/rerank` 接口，主流网关（Cohere / SiliconFlow / Magpie）均采用标准 HTTP JSON 协议：

- 请求：`POST {BASE_URL}/rerank`，Body 含 `model`、`query`、`documents: list[str]`、`top_n`。
- 响应：`{"results": [{"index": 1, "document": null, "relevance_score": 0.99}, ...]}`。注意 `document` 字段经常为 `null`，必须用 `index` 回到原候选列表 `chunks[index]` 找回完整的 `chunk_id`、`title` 与 `source_id`。

为避免循环导入，本步新建独立模块 `app/services/rerank.py`，**单向依赖** `app/services/rag.py`：

```python
"""Cross-Encoder Rerank 精排服务与三档统一检索编排入口（单向依赖 rag.py，杜绝循环导入）。"""

import logging
from dataclasses import replace
from typing import Literal, get_args

import httpx
from sqlalchemy.orm import Session

from app.config import API_KEY, BASE_URL, RERANK_MODEL
from app.services.rag import (
    DEFAULT_TOP_K,
    RetrievedChunk,
    search_user_chunks,
    search_user_chunks_hybrid,
)

logger = logging.getLogger(__name__)

# /rerank 外部 HTTP 请求超时时间（秒）
# 踩过的坑：timeout 必须作为 httpx.post(..., timeout=...) 的参数传，绝不能塞进 json={...} 请求体里！
DEFAULT_RERANK_TIMEOUT = 30.0

# 对外暴露的三档检索模式：
#   - "vector"：只查向量（RAG v1 基线，最快最省钱，但精确工单号易漏）
#   - "hybrid"：向量 + 全文双路 RRF（日常甜点位，零额外模型费用，补齐精确编号）
#   - "hybrid_rerank"：双路 RRF 粗排 + Cross-Encoder 精排（首位命中最准，但多一次外部网络请求延迟与费用）
RetrievalMode = Literal["vector", "hybrid", "hybrid_rerank"]

# 送进 Cross-Encoder 复试的最小候选条数：
# 遵循“上宽下窄”漏斗，即使最终只要 top_k=5，也先捞至少 15 条给重排模型细读挑选，避免好切片在粗排就被提前切掉
MIN_RERANK_CANDIDATES = 15


def rerank_chunks(
    query: str,  # 用户的原始问句
    chunks: list[RetrievedChunk],  # 粗排（如 RRF）捞出来的候选切片列表
    *,
    top_k: int,  # 精排后最终保留前几条
    model: str | None = None,  # 指定 Rerank 模型，None 时读取 .env 的 LLM_RERANK_MODEL
    fallback_on_error: bool = True,  # 故障开关：True=线上优雅降级回原顺序保可用；False=离线评测直接抛错防静默造假
) -> list[RetrievedChunk]:
    """调用 Cross-Encoder /rerank 协议对候选切片精排，支持按开关优雅降级回原顺序。"""
    # 1. 编程参数错误（top_k <= 0）必须挡在 try 块外面：这是调用方写错了代码，绝不能被降级逻辑静默吞掉
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    cleaned_query = query.strip()

    # 2. 空提问或空候选列表直接早退：零外部 HTTP 请求
    if not cleaned_query or not chunks:
        return []

    target_model = model or RERANK_MODEL

    try:
        # 3. 环境变量配置检查放在 try 里面：
        #    - 线上（fallback_on_error=True）：就算忘了配 LLM_RERANK_MODEL，也会降级回原 RRF 顺序，问答接口不至于全挂
        #    - 离线评测（fallback_on_error=False）：立刻抛 RuntimeError 叫停评测，防止你以为在测 Rerank，实际静默跑成了 RRF
        if not BASE_URL or not API_KEY or not target_model:
            raise RuntimeError(
                "请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_RERANK_MODEL"
            )

        # 4. 发起 /rerank 外部 HTTP 请求（Cohere/SiliconFlow 通用协议，OpenAI 官方 SDK 未内置，所以直接用 httpx.post）
        response = httpx.post(
            f"{BASE_URL}/rerank",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={
                "model": target_model,
                "query": cleaned_query,
                "documents": [chunk.content for chunk in chunks],
                "top_n": min(top_k, len(chunks)),
            },
            timeout=DEFAULT_RERANK_TIMEOUT,
        )
        # 如果网关返回 4xx/5xx，立刻抛 HTTPStatusError 走下方异常处理
        response.raise_for_status()

        response_body = response.json()
        ranked_items = response_body.get("results")

        # 5. 校验上游返回格式：必须是非空 list（防止网关返回 {"results": []} 时误把原本有结果的候选全清光）
        if not isinstance(ranked_items, list) or not ranked_items:
            raise RuntimeError("Rerank 返回结果为空或格式非法")

        # 6. 按下标 index 回绑原 RetrievedChunk 对象，并换上 Cross-Encoder 打出的相关性精排分（约 0~1）
        reranked_chunks: list[RetrievedChunk] = []
        for item in ranked_items:
            reranked_chunk = replace(
                chunks[item["index"]],
                score=float(item["relevance_score"]),
            )
            reranked_chunks.append(reranked_chunk)

        # 7. 精排分降序 + chunk_id 升序确定性破平局（哪怕上游网关没排好序，这里也自己兜底排一次）
        reranked_chunks.sort(key=lambda item: (-item.score, item.chunk_id))
    except (
        httpx.HTTPError,
        RuntimeError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ) as exc:
        # 8. 失败分支正反两面控制：
        #    - fallback_on_error=False（离线评测 / 严格调试）：直接裸 raise，保留最原始的异常类型与堆栈方便排查
        #    - fallback_on_error=True（生产线上）：记一条 warning 告警日志，然后直接截取粗排原顺序 chunks[:top_k] 顶上保可用性
        if not fallback_on_error:
            raise
        logger.warning("Rerank 调用失败，降级回原顺序: %s", exc)
        return chunks[:top_k]

    return reranked_chunks[:top_k]


def retrieve_user_chunks(
    db: Session,
    user_id: str,
    query: str,
    *,
    top_k: int = DEFAULT_TOP_K,  # 最终要返回几条切片
    min_score: float | None = None,  # 向量余弦相似度门槛（[-1, 1]），仅作用于向量路
    mode: RetrievalMode = "hybrid_rerank",  # 检索档位：vector / hybrid / hybrid_rerank
    embedding_model: str | None = None,  # 可选指定向量模型，None 时读 .env 的 LLM_EMBEDDING_MODEL
    rerank_model: str | None = None,  # 可选指定重排模型，None 时读 .env 的 LLM_RERANK_MODEL
    rerank_fallback: bool = True,  # 仅对 hybrid_rerank 生效：Rerank 故障时是否降级回 RRF 顺序
) -> list[RetrievedChunk]:
    """统一检索总调度入口：按 mode 分发到纯向量、双路 RRF 或双路 RRF + Cross-Encoder 重排。"""
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    if min_score is not None and (min_score < -1.0 or min_score > 1.0):
        raise ValueError("余弦相似度不可能超出 [-1, 1]")

    # Python 3.13 里不能直接写 `mode not in RetrievalMode`（对 Literal 做 in 成员判断会报错或恒假），必须先用 get_args 解包成元组
    if mode not in get_args(RetrievalMode):
        raise ValueError("mode 必须是 'vector', 'hybrid', 'hybrid_rerank' 其中一个")

    cleaned_query = query.strip()
    if cleaned_query == "":
        return []

    if mode == "vector":
        return search_user_chunks(
            db,
            user_id,
            cleaned_query,
            top_k=top_k,
            min_score=min_score,
            model=embedding_model,
        )

    if mode == "hybrid":
        return search_user_chunks_hybrid(
            db,
            user_id,
            cleaned_query,
            top_k=top_k,
            min_score=min_score,
            model=embedding_model,
        )

    if mode == "hybrid_rerank":
        rerank_pool_size = max(top_k * 3, MIN_RERANK_CANDIDATES)
        rerank_candidates = search_user_chunks_hybrid(
            db,
            user_id,
            cleaned_query,
            top_k=rerank_pool_size,
            min_score=min_score,
            model=embedding_model,
        )
        # 粗排 0 命中直接短路返回 []，省掉一次毫无意义的 Rerank 外部网络请求
        if not rerank_candidates:
            return []

        return rerank_chunks(
            cleaned_query,
            rerank_candidates,
            top_k=top_k,
            model=rerank_model,
            fallback_on_error=rerank_fallback,
        )

    return []
```

---

## 3. 配置、Schema、路由与评测严格守卫（增量改动）

### 配置与请求体：[app/config.py](../app/config.py) & [app/schemas.py](../app/schemas.py)

在 `app/config.py` 末尾新增延迟校验配置（避免阻断纯数据库迁移或旧 CRUD 测试）：

```python
# ... 前序配置省略，详见 app/config.py ...
# Cross-Encoder Rerank 模型名同样延迟校验：仅在触发 hybrid_rerank 时由 app/services/rerank.py 检查
RERANK_MODEL = os.getenv("LLM_RERANK_MODEL", "")
```

在 `app/schemas.py` 为 `RagSearchRequest` 和 `RagAskRequest` 增加 `mode` 字段，默认值刻意保持 `"vector"` 以兼容所有历史调用方：

```python
# ... 前序字段省略，详见 app/schemas.py ...
class RagSearchRequest(ForbidBaseModel):
    # ... query / top_k / min_score 省略 ...
    # 检索模式默认保持 "vector" 兼容旧接口契约；支持显式切换 "hybrid"（双路 RRF）或 "hybrid_rerank"（加精排）
    mode: RetrievalMode = "vector"
```

### 路由接入：[app/routers/rag.py](../app/routers/rag.py)

`/api/v2/rag/search` 与 `/api/v2/rag/ask` 统一改调 `retrieve_user_chunks(..., mode=data.mode)`：

```python
# ... 前序鉴权、配额与 db.rollback() 省略，详见 app/routers/rag.py ...
user_chunks = retrieve_user_chunks(
    db=db,
    user_id=user_id,
    query=data.query,  # /rag/ask 中为 data.question
    top_k=data.top_k,
    min_score=data.min_score,
    mode=data.mode,
)
```

### 评测防静默降级守卫：[evals/run_rag_eval.py](../evals/run_rag_eval.py)

在 [evals/run_rag_eval.py](../evals/run_rag_eval.py) 中新增 `--retrieval-mode vector|hybrid|hybrid_rerank`。跑 `hybrid_rerank` 时通过包装器强制注入 `rerank_fallback=False`（并在 `finally` 块恢复），严防 Rerank 故障静默退化污染评测成绩：

```python
# ... 前序外层事务与切块策略覆盖省略，详见 evals/run_rag_eval.py ...
# 离线评测跑 hybrid_rerank 时强制关闭静默降级（rerank_fallback=False），严防 Rerank 挂掉却悄悄冒充成 RRF 成绩
if retrieval_mode == "hybrid_rerank":

    def _strict_eval_retriever(*args, **kwargs):
        kwargs["rerank_fallback"] = False
        return original_retriever(*args, **kwargs)

    rag_router.retrieve_user_chunks = _strict_eval_retriever
```

---

## 4. 40 题同卷四代真实对比（`v0 → v1 → v2a → v2b`）

双轮评测命令（Chat `auto/deepseek-v4.1-flash`，Embedding `siliconflow/Pro/BAAI/bge-m3`，Rerank `siliconflow/Pro/BAAI/bge-reranker-v2-m3`）：

```bash
uv run python -m evals.run_rag_eval --tag v2-hybrid --retrieval-mode hybrid --with-judge
```

```bash
uv run python -m evals.run_rag_eval --tag v2-hybrid-rerank --retrieval-mode hybrid_rerank --with-judge
```

四份真实报告汇总对照（[v0-baseline.json](../evals/reports/v0-baseline.json) / [v1-chunking.json](../evals/reports/v1-chunking.json) / [v2-hybrid.json](../evals/reports/v2-hybrid.json) / [v2-hybrid-rerank.json](../evals/reports/v2-hybrid-rerank.json)）：

| 评测维度 | `v0-baseline` | `v1-chunking` | `v2-hybrid` | `v2-hybrid-rerank` |
| :--- | :---: | :---: | :---: | :---: |
| **总通过率** | 39/40 (97.5%) | **40/40 (100.0%)** | **40/40 (100.0%)** | 38/40 (95.0%) |
| **Recall@5** | 100.0% | 100.0% | 100.0% | 100.0% |
| **MRR（首位命中质量）** | 98.4% | 98.4% | 98.4% | **100.0%** |
| **Top-5 目标块占比** | 47.5% | 53.8% | 55.6% | **59.4%** |
| **引用 / 拒答 / 忠实度** | 100% / 100% / 100% | 100% / 100% / 100% | 100% / 100% / 100% | 100% / 100% / 100% |
| **安全门禁（越权 / 注入）** | 0 / 0 PASS | 0 / 0 PASS | 0 / 0 PASS | 0 / 0 PASS |
| **P50 / P95 延迟** | 1787 / 2822 ms | 1836 / 3519 ms | 2150 / 4204 ms | **3108 / 8249 ms** |
| **Tokens（输入 / 输出）** | 48788 / 4731 | 49804 / 4743 | 50094 / 4722 | 51173 / 4847 |

### 四道关键题目的根因剖析

1. **`Q-20`（精确工单号 `INC-2026-0814`）**：`v0` 和 `v1` 连续两代排 `#2`（`RR = 0.5`），开启 `v2-hybrid` 后靠全文倒排立刻跃升 **`#1`（`RR = 1.0`）**。
2. **`Q-17`（双编号跨文档 `ERR-K8S-137` + `ALERT-QUEUE-8011`）**：`v2-hybrid` 的 OR 查询被“排查 / 扩容”通用词干扰，把噪声笔记推到 `#1`（`RR` 跌至 `0.5`）；`v2-hybrid-rerank` 精排后直接把两篇正主排到 `#1 / #2`，**把整套 40 题 MRR 首次拉到 100.0%**。
3. **`Q-02`（单篇追问 3 个零散事实：隔离级别 + 端口 `3306` + 锁超时）**：`v2-hybrid-rerank` 精排给讲隔离级别与锁的 4 个核心块打了超高分，把顺带提了一句 `3306` 的边缘块挤出了 Top-5，导致模型如实拒答端口信息触发漏词 FAIL。这说明 Cross-Encoder 并非无条件碾压，**一句话混问多个分散小事实时反而可能挤掉次要事实块**。
4. **`Q-13`（PG vs MySQL 对比）**：`v2-hybrid-rerank` 模型完全答对了（写出了“读已提交”），忠实度裁判也通过了，只是这次没顺带写英文 `Read Committed`，撞上硬编码 `must_words` 字符串规则——属于离线规则评测的测量噪音，而非检索失败。

---

## 5. 实战踩坑记录

### 坑 1：把 `timeout` 误写进 `httpx.post(..., json={...})` 请求体

**触发条件**：初版手写 `rerank_chunks` 时，把超时参数写进了发送给上游网关的 JSON 字典里。

```python
# ❌ timeout 进了 JSON 请求体，既不会生效（甚至可能被上游拒收 400），底层网络请求依然无限挂起
resp = httpx.post(
    f"{BASE_URL}/rerank",
    json={"model": target_model, "query": cleaned_query, ..., "timeout": DEFAULT_RERANK_TIMEOUT},
)

# ✅ timeout 作为 httpx.post 的顶层关键字参数传入
response = httpx.post(
    f"{BASE_URL}/rerank",
    headers={"Authorization": f"Bearer {API_KEY}"},
    json={"model": target_model, "query": cleaned_query, ...},
    timeout=DEFAULT_RERANK_TIMEOUT,
)
```

**底层根因**：`json={...}` 序列化后是发给远端服务器的 HTTP Body，而 `httpx.post(..., timeout=...)` 才是控制本地 TCP 连接与读取超时的客户端参数。

### 坑 2：环境变量校验写在 `try` 块外面，导致线上漏配时无法优雅降级

**触发条件**：上线环境中未配置 `LLM_RERANK_MODEL`，但希望 `fallback_on_error=True` 自动退回 RRF 顺序。

```python
# ❌ 放在 try 块外面：即使 fallback_on_error=True 也会直接抛 500/502 崩掉
if not BASE_URL or not API_KEY or not target_model:
    raise RuntimeError("缺少配置")
try:
    ...

# ✅ 编程参数错（top_k <= 0）放 try 外；环境配置与网络调用放 try 内，统一受 fallback_on_error 控制
if top_k <= 0:
    raise ValueError("top_k 必须大于 0")
try:
    if not BASE_URL or not API_KEY or not target_model:
        raise RuntimeError("缺少配置")
    ...
```

**底层根因**：清晰区分**代码调用错误（必须炸）**与**外部依赖/环境缺失（线上可降级、评测必须炸）**，才不会既吞掉真实 Bug 又在生产环境下脆弱崩溃。

### 坑 3：`retrieve_user_chunks` 把固定复试池大小误传给所有模式

**触发条件**：初版编写三档调度时，直接给 `vector`、`hybrid` 和 `hybrid_rerank` 都传了 `top_k=MIN_RERANK_CANDIDATES`（15）。

```python
# ❌ 用户要 top_k=5，vector/hybrid 却吐出 15 条；用户要 top_k=20，hybrid_rerank 却只捞 15 条给精排
if mode == "vector":
    return search_user_chunks(..., top_k=MIN_RERANK_CANDIDATES)
if mode == "hybrid_rerank":
    candidates = search_user_chunks_hybrid(..., top_k=MIN_RERANK_CANDIDATES)

# ✅ 前两档严格按 top_k 返回；hybrid_rerank 动态放大为 max(top_k * 3, MIN_RERANK_CANDIDATES)
if mode == "vector":
    return search_user_chunks(..., top_k=top_k)
if mode == "hybrid_rerank":
    rerank_pool_size = max(top_k * 3, MIN_RERANK_CANDIDATES)
    rerank_candidates = search_user_chunks_hybrid(..., top_k=rerank_pool_size)
```

**底层根因**：只有后面还跟着精排截断阶段时才需要放大候选池；直接返回给调用方的模式必须严格遵守请求的 `top_k`，而放大公式必须随 `top_k` 动态扩展（如 `top_k=10` 需捞 `30` 条）。

### 坑 4：Python 3.13 不能直接写 `mode not in LiteralType`

**触发条件**：校验 `mode` 是否合法时写 `if mode not in RetrievalMode:`。

```python
# ❌ Literal 是类型注解对象，不是运行时元组，直接做 in 成员判断会报错或恒假
if mode not in RetrievalMode:
    raise ValueError(...)

# ✅ 使用 typing.get_args 解包出真实元组 ('vector', 'hybrid', 'hybrid_rerank')
if mode not in get_args(RetrievalMode):
    raise ValueError(...)
```

**底层根因**：Python 的 `typing.Literal[...]` 类比 TypeScript 的联合类型，运行时并非容器集合，必须借助 `get_args()` 取出其中的字面量元组。

---

## 6. 生产选型权衡

没有“永远开最贵档位就是最好”的银弹，线上应按业务 SLA 与成本分层选型：

- **`vector`**：延迟和费用极度敏感、语料里几乎没有精确编号与专有参数时选用。
- **`hybrid`（日常性价比甜点位）**：只用本地 PostgreSQL `GIN` + Python RRF，**零额外模型费用、P50 仅多 ~300ms**，就能把精确工单号拉回首位并显著提升 Top-5 纯度。
- **`hybrid_rerank`（高精度场景）**：候选噪声多、对首位命中（MRR）要求极高，且能接受 **+1s P50 延迟、P95 翻倍与额外精排调用费**时开启，并保持 `fallback_on_error=True`。

---

## 7. 30 秒速查 Q&A

### Q1：为什么不能把知识库里 5000 条切片直接全扔给 Cross-Encoder？

Cross-Encoder 需要把 `[问题, 切片]` 拼在一起在线逐条跑模型推理，无法像 Bi-Encoder 那样提前算好向量存库。直接扫全库既巨慢又巨贵，因此必须先用向量/全文粗排捞 15～30 条，再交给它精排。

### Q2：为什么 `fallback_on_error` 在线上默认 `True`，而在离线评测里强制设成 `False`？

线上优先保服务可用，Rerank 挂了自动退回 RRF 排序依然能正常回答；离线评测优先保数据真实，如果静默降级不报错，会把 RRF 的成绩误当成 Rerank 写进对照报告造成严重误导。

### Q3：为什么 `rerank.py` 要单独拆一个文件，而不是全塞进 `rag.py`？

拆分后形成单向依赖（`rerank.py -> rag.py`），避免模块循环导入，同时也把“数据库入库/基础召回”与“外部精排协议/三档总编排”的职责边界切得干干净净。

### Q4：粗排已经返回空列表 `[]` 时，还需要调用 `/rerank` 吗？

绝对不需要。`retrieve_user_chunks` 在拿到空 `rerank_candidates` 时直接早退返回 `[]`，既省一次外部 HTTP 往返，也避免上游接口对空 `documents: []` 报 400。
