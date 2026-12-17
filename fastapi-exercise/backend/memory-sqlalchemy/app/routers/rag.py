"""RAG 检索与问答路由：纯语义切片检索，以及带可信引用回绑、无依据拒答与记账的问答闭环。"""

import json
import time
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from openai import APIError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import MODEL
from app.deps import get_current_user, get_db
from app.models import LlmCallLog, User
from app.prompts import RAG_NO_EVIDENCE_ANSWER, build_rag_ask_messages
from app.schemas import (
    NoQuery,
    RagAnswerData,
    RagAskPublic,
    RagAskRequest,
    RagChunkPublic,
    RagSearchPublic,
    RagSearchRequest,
)
from app.services.llm import MAX_ATTEMPTS, generate_chat_reply
from app.services.quota import DailyQuotaExceededError, check_daily_llm_quota
from app.services.rerank import retrieve_user_chunks

router = APIRouter(prefix="/api/v2", tags=["rag"])


@router.post(
    "/rag/search",
    status_code=status.HTTP_200_OK,
    response_model=RagSearchPublic,
)
def rag_search(
    query: Annotated[NoQuery, Query()],
    data: Annotated[RagSearchRequest, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """纯只读语义检索：将用户问题向量化并按 SQL 强隔离下推召回 Top-K 切片（不调聊天 LLM）。"""
    # 提前解包 user_id 并结束 get_current_user 留下的只读事务，避免等待外部 Embedding API 时连接挂成 idle in transaction
    user_id = current_user.id

    db.rollback()

    # ValueError（参数或模型维度不合法）映射 422；APIError/RuntimeError（上游网关故障或 .env 漏配）映射 502，异常先 rollback 清理事务
    try:
        user_chunks = retrieve_user_chunks(
            db=db,
            user_id=user_id,
            query=data.query,
            top_k=data.top_k,
            min_score=data.min_score,
            mode=data.mode,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    except (APIError, RuntimeError):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="上游 Embedding 网关故障或缺少配置",
        )
    return {"query": data.query, "items": user_chunks}


@router.post(
    "/rag/ask",
    status_code=status.HTTP_200_OK,
    response_model=RagAskPublic,
)
def rag_ask(
    query: Annotated[NoQuery, Query()],
    data: Annotated[RagAskRequest, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """基于个人知识库的 RAG 问答：先检索、零命中短路拒答、结构化输出 + 白名单回绑真实来源。"""
    # 1. 提前解包 user_id，入口先查当日 LLM 配额：超限直接 429，同时挡住后面的 Embedding 与 LLM 两次外部费用
    user_id = current_user.id

    try:
        check_daily_llm_quota(db=db, user_id=user_id)
    except DailyQuotaExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        )

    # 结束鉴权与配额查询留下的只读事务，绝不占着数据库连接去调外部 Embedding / LLM 接口
    db.rollback()

    # 2. 检索当前用户生效版本的 Top-K 切片，并建本轮白名单字典 chunk_map（模型绝不能伪造或越界引用）
    chunk_map = {}

    try:
        user_chunks = retrieve_user_chunks(
            db=db,
            user_id=user_id,
            query=data.question,
            top_k=data.top_k,
            min_score=data.min_score,
            mode=data.mode,
        )
        for user_chunk in user_chunks:
            chunk_map[user_chunk.chunk_id] = user_chunk
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    except (APIError, RuntimeError):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="上游 Embedding 网关故障或缺少配置",
        )

    # 3. 零命中直接短路拒答（attempts=0，零 LLM 账单、零幻觉、省钱低延迟）
    if not user_chunks:
        return RagAskPublic(
            question=data.question,
            answered=False,
            answer=RAG_NO_EVIDENCE_ANSWER,
            citations=[],
            attempts=0,
        )

    # 4. 拼装防注入结构化 Prompt：RetrievedChunk 是 dataclass，需显式转成 dict 列表传入
    rag_ask_messages = build_rag_ask_messages(
        question=data.question,
        chunks=[
            {"chunk_id": c.chunk_id, "title": c.title, "content": c.content}
            for c in user_chunks
        ],
        schema_json=json.dumps(RagAnswerData.model_json_schema(), ensure_ascii=False),
    )

    # 5. 在 MAX_ATTEMPTS 上限内调模型并做严格结构化校验，每次真实调用无论成败均独立记账
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.perf_counter()
        try:
            llm_reply = generate_chat_reply(
                messages=rag_ask_messages,
                response_format={"type": "json_object"},
            )
        except (RuntimeError, APIError) as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_llm_call_log = LlmCallLog(
                user_id=user_id,
                req_model=MODEL or "unconfigured",
                status="error",
                latency_ms=latency_ms,
                error_message=f"{type(exc).__name__}: {exc}"[:500],
            )
            db.add(error_llm_call_log)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI 模型失败",
            )

        # try 块严格只包模型输出校验与落账，绝不把后面服务端构造 RagAskPublic 放进来（否则服务端自身 Bug 会被误判成模型错重试 3 次）
        try:
            extract_data = RagAnswerData.model_validate_json(llm_reply.content)

            ok_llm_call_log = LlmCallLog(
                user_id=user_id,
                req_model=llm_reply.req_model,
                res_model=llm_reply.res_model,
                status="ok",
                finish_reason=llm_reply.finish_reason,
                prompt_tokens=llm_reply.prompt_tokens,
                completion_tokens=llm_reply.completion_tokens,
                latency_ms=llm_reply.latency_ms,
            )

            db.add(ok_llm_call_log)

            db.commit()

        except ValidationError as exc:
            error_llm_call_log = LlmCallLog(
                user_id=user_id,
                req_model=llm_reply.req_model,
                res_model=llm_reply.res_model,
                status="error",
                finish_reason=llm_reply.finish_reason,
                prompt_tokens=llm_reply.prompt_tokens,
                completion_tokens=llm_reply.completion_tokens,
                latency_ms=llm_reply.latency_ms,
                error_message=f"ValidationError: {exc}"[:500],
            )
            db.add(error_llm_call_log)
            db.commit()

            # 控制流正反两面：未达上限（attempt 1/2）把错答与校验报错拼回上下文让模型定向自纠；
            # 已达上限（attempt == 3）立刻终止重试返 502，避免死循环烧光预算（每次失败均已独立落账）
            if attempt < MAX_ATTEMPTS:
                rag_ask_messages.append(
                    {"role": "assistant", "content": llm_reply.content}
                )
                rag_ask_messages.append(
                    {
                        "role": "user",
                        "content": f"你刚才的输出未通过结构化校验，报错如下：\n{exc}\n请严格按报错修正，只输出符合 JSON Schema 的合法 JSON 对象。",
                    }
                )
                continue
            else:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="模型输出未能通过结构化校验",
                )

        # 6. 服务端白名单过滤 + 保序去重（类比前端拿 IDs 去权威 Map 查表）：
        #    例：模型吐 ["c1", "fake-999", "c1"] -> "fake-999" 不在 chunk_map 被丢弃，第 2 个 "c1" 在 seen 中被去重，只留 ["c1"]；
        #    注意必须同步 seen.add(cited_chunk_id)，漏写会让 seen 永远为空、重复 ID 穿透
        real_cited_chunk_ids = []
        seen: set[str] = set()

        for cited_chunk_id in extract_data.cited_chunk_ids:
            if cited_chunk_id in chunk_map and cited_chunk_id not in seen:
                real_cited_chunk_ids.append(cited_chunk_id)
                seen.add(cited_chunk_id)

        final_answered = extract_data.answered
        final_answer = extract_data.answer
        citations = [
            RagChunkPublic.model_validate(chunk_map[cid])
            for cid in real_cited_chunk_ids
        ]

        # 7. 守住双不变量（正反两面兜底）：
        #    - answered=False（例：模型诚实拒答但手滑带了 ["c1"]）=> 保留模型中文拒答说明，强制 citations=[]
        #    - answered=True 但 citations=[]（例：模型靠通识硬答或全编假 ID ["fake"]）=> 推翻模型结论，降级为拒答并换回 RAG_NO_EVIDENCE_ANSWER
        if not final_answered:
            citations = []
        else:
            if not citations:
                final_answered = False
                citations = []
                final_answer = RAG_NO_EVIDENCE_ANSWER

        return RagAskPublic(
            question=data.question,
            answered=final_answered,
            answer=final_answer,
            citations=citations,
            attempts=attempt,
        )
