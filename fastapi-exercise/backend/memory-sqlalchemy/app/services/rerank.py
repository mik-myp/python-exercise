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
    # 为什么 Cross-Encoder 比向量检索（Bi-Encoder）更准但更慢？
    #   - 向量检索（Bi-Encoder）：提前把每条切片单独压成向量存进数据库，提问时只把问题压成 1 个向量算距离；
    #     快到毫秒级，但“问题”和“切片”在编码时从未见过面，细节对齐能力有限。
    #   - 重排模型（Cross-Encoder）：把 [问题, 切片原文] 拼成一对直接喂进模型逐字交叉比对，
    #     每个词都能互相做注意力核对，所以准得多；但没法提前存向量，只能每次在线逐条现算，因此更慢更贵，只能用在漏斗最后几十条上。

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
        #    documents 按原列表顺序只传纯文本正文；top_n 告诉上游最多返回几条（不能超过候选总数）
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
        #    例：网关返回 [{"index": 1, "document": null, "relevance_score": 0.99}, ...]
        #    注意响应里 document 经常是 null，所以我们靠 chunks[item["index"]] 找回原切片完整元数据（chunk_id/title/source_id 等）
        #    同时用 dataclasses.replace 生成新对象，不原地污染入参 chunks 里的旧分数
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
    # 1. 入口统一参数校验
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    if min_score is not None and (min_score < -1.0 or min_score > 1.0):
        raise ValueError("余弦相似度不可能超出 [-1, 1]")

    # Python 3.13 里不能直接写 `mode not in RetrievalMode`（对 Literal 做 in 成员判断会报错或恒假），必须先用 get_args 解包成元组
    if mode not in get_args(RetrievalMode):
        raise ValueError("mode 必须是 'vector', 'hybrid', 'hybrid_rerank' 其中一个")

    # 2. 纯空白提问直接早退，零外部请求、零查库
    cleaned_query = query.strip()
    if cleaned_query == "":
        return []

    # 3. 档位一（纯向量）：兼容 RAG v0/v1，要 top_k 条直接让向量路查 top_k 条
    if mode == "vector":
        return search_user_chunks(
            db,
            user_id,
            cleaned_query,
            top_k=top_k,
            min_score=min_score,
            model=embedding_model,
        )

    # 4. 档位二（双路混合 RRF）：不调 Rerank，要 top_k 条直接让混合检索融出 top_k 条
    if mode == "hybrid":
        return search_user_chunks_hybrid(
            db,
            user_id,
            cleaned_query,
            top_k=top_k,
            min_score=min_score,
            model=embedding_model,
        )

    # 5. 档位三（双路混合 RRF + Cross-Encoder 精排）：两阶段漏斗
    #    例：用户要 top_k=5 -> 先放大捞 max(5*3, 15) = 15 条粗排候选 -> 再送给 Rerank 精排截出最终 5 条；
    #    如果用户要 top_k=10 -> 先捞 max(10*3, 15) = 30 条粗排候选 -> 再精排截出 10 条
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
