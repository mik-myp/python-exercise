"""聊天会话、多轮对话与调用账本路由（含同步落库、异步 SSE 流式与查账接口）。"""

import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from fastapi.responses import StreamingResponse
from openai import APIError
from openai.types.chat import ChatCompletionMessageParam
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import MODEL
from app.db import SessionLocal
from app.deps import get_current_user, get_db
from app.models import ChatMessage, ChatSession, LlmCallLog, User
from app.prompts import CHAT_SYSTEM_PROMPT, STREAM_CHAT_SYSTEM_PROMPT
from app.schemas import (
    ChatMessageCreate,
    ChatMessageListPublic,
    ChatSessionCreate,
    ChatSessionListPublic,
    ChatSessionPublic,
    ChatTurnPublic,
    LlmCallLogListPublic,
    NoQuery,
)
from app.services.context import (
    DEFAULT_TOOL_RESERVE_TOKENS,
    ContextBudgetExceededError,
    build_chat_messages_with_budget,
)
from app.services.llm import (
    LlmStreamStats,
    format_sse,
    generate_chat_reply,
    stream_chat_reply,
)
from app.services.quota import DailyQuotaExceededError, check_daily_llm_quota
from app.services.tools import CHAT_TOOLS, execute_user_tool

MAX_TOOL_ROUNDS = 4

router = APIRouter(prefix="/api/v2", tags=["chat"])


@router.post(
    "/chat/sessions",
    response_model=ChatSessionPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    query: Annotated[NoQuery, Query()],
    data: Annotated[ChatSessionCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """为当前登录用户新建聊天会话，未传标题时回退到默认标题。"""
    # 1. 显式传入 title=None 不会触发数据库 server_default，需手动回退为 "新对话"
    session = ChatSession(
        title=data.title if data.title is not None else "新对话",
        user_id=current_user.id,
    )

    # 2. 写入数据库并返回 ORM 实例，由 ChatSessionPublic 自动映射 session_id
    db.add(session)
    db.commit()

    return session


@router.get(
    "/chat/sessions",
    response_model=ChatSessionListPublic,
    status_code=status.HTTP_200_OK,
)
def get_sessions(
    query: Annotated[NoQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """查询当前用户的全部会话，按最近活跃时间倒序、主键升序稳定排序。"""
    # 仅查询当前用户归属的会话；追加 id 升序打破同时间戳并列，保证分页与展示顺序稳定
    sessions = db.scalars(
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc(), ChatSession.id.asc())
    ).all()

    return {"items": sessions}


@router.get(
    "/chat/sessions/{session_id}/messages",
    response_model=ChatMessageListPublic,
    status_code=status.HTTP_200_OK,
)
def get_session_messages(
    query: Annotated[NoQuery, Query()],
    session_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """按 seq 升序查询指定会话的全部历史消息，非本人或不存在统一返回 404。"""
    # 1. 同时校验 session_id 与 user_id，防止跨用户读取他人会话并避免 403 泄密
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.user_id == current_user.id,
            ChatSession.id == session_id,
        )
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在",
        )

    # 2. 按会话内严格递增序号 seq 升序返回，不依赖可能相同的 created_at
    messages = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.seq.asc())
    ).all()

    return {"items": messages}


@router.post(
    "/chat/sessions/{session_id}/messages",
    response_model=ChatTurnPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_messages(
    query: Annotated[NoQuery, Query()],
    session_id: Annotated[str, Path()],
    data: Annotated[ChatMessageCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """在指定会话发送消息、携带历史调用模型，并一次短事务落库本轮问答与调用账单。"""
    # 1. 校验会话存在且归属当前用户
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.user_id == current_user.id,
            ChatSession.id == session_id,
        )
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在",
        )

    # 1.5 检查当前用户今日调用配额：必须放在 404 校验之后（防越权探配额），调模型之前（超限返 429 零扣费）
    try:
        check_daily_llm_quota(db=db, user_id=current_user.id)
    except DailyQuotaExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        )

    # 2. 按 seq 升序读取历史消息，只提取协议规定的 role 和 content（绝不夹带 seq 等内部字段）
    history = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.seq.asc())
    ).all()

    history_messages: list[ChatCompletionMessageParam] = [
        {"role": item.role, "content": item.content} for item in history
    ]
    # 2.5 按显式上下文预算倒序裁剪历史：同步聊天带了 3 个工具，多预留 600 tokens；若本轮输入本身超预算直接返 422
    try:
        messages, _ = build_chat_messages_with_budget(
            system_prompt=CHAT_SYSTEM_PROMPT,
            history_messages=history_messages,
            user_content=data.content,
            extra_reserve_tokens=DEFAULT_TOOL_RESERVE_TOKENS,
        )
    except ContextBudgetExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )

    # 3. 基于历史最后一条的 seq 递增序号，避免后续删消息后 len(history) 撞唯一约束
    last_seq = history[-1].seq if history else 0
    user_seq = last_seq + 1
    assistant_seq = user_seq + 1

    # 4. 进入多轮 Tool Calling 循环（最多 MAX_TOOL_ROUNDS 轮），每轮真实调用独立记账
    for _ in range(MAX_TOOL_ROUNDS):
        start = time.perf_counter()
        try:
            llm_reply = generate_chat_reply(
                messages=messages, tools=CHAT_TOOLS, tool_choice="auto"
            )
        except (RuntimeError, APIError) as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_llm_call_log = LlmCallLog(
                user_id=current_user.id,
                session_id=session_id,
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

        if llm_reply.tool_calls:
            # 4a. 工具轮先独立落账并提交，再配对回填 assistant 申请单与本地只读工具结果
            ok_llm_call_log = LlmCallLog(
                user_id=current_user.id,
                session_id=session_id,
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
            messages.append(llm_reply.assistant_message)
            for tc in llm_reply.tool_calls:
                result_str = execute_user_tool(
                    db=db,
                    user_id=current_user.id,
                    name=tc["name"],
                    raw_arguments=tc["arguments"],
                )
                messages.append(
                    {"role": "tool", "tool_call_id": tc["id"], "content": result_str}
                )
            # 结束本轮只读工具查询开启的隐式读事务，避免下一轮调外部模型时连接处于 idle in transaction
            db.rollback()
        else:
            # 5. 拿到最终正文：先 flush 生成 assistant_message.id，再同事务写入最终账单并刷新活跃时间
            user_message = ChatMessage(
                session_id=session_id,
                seq=user_seq,
                role="user",
                content=data.content,
            )
            assistant_message = ChatMessage(
                session_id=session_id,
                seq=assistant_seq,
                role="assistant",
                content=llm_reply.content,
            )

            db.add_all([user_message, assistant_message])
            db.flush()

            ok_llm_call_log = LlmCallLog(
                user_id=current_user.id,
                session_id=session_id,
                assistant_message_id=assistant_message.id,
                req_model=llm_reply.req_model,
                res_model=llm_reply.res_model,
                status="ok",
                finish_reason=llm_reply.finish_reason,
                prompt_tokens=llm_reply.prompt_tokens,
                completion_tokens=llm_reply.completion_tokens,
                latency_ms=llm_reply.latency_ms,
            )

            db.add(ok_llm_call_log)
            session.updated_at = datetime.now(UTC)
            db.commit()

            return {
                "user_message": user_message,
                "assistant_message": assistant_message,
            }

    # 6. 跑满最大轮数仍未收敛：由后端强制熔断，前面各轮真实账单已留底、消息表零脏数据
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="AI 工具调用超过最大轮数上限",
    )


@router.post("/chat/sessions/{session_id}/messages/stream")
def create_stream_messages(
    query: Annotated[NoQuery, Query()],
    session_id: Annotated[str, Path()],
    data: Annotated[ChatMessageCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """流式发送聊天消息：前置查库验权，推流中零占数据库连接，完成后短事务落库并记账。"""
    # 1. 推流前先校验会话归属；此时响应头尚未发出，失败仍返回标准 404 JSON
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.user_id == current_user.id,
            ChatSession.id == session_id,
        )
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在",
        )
    # 1.5 推流前检查当日调用配额：超限时响应头尚未发出，仍能返回标准 429 JSON（零扣费）
    try:
        check_daily_llm_quota(db=db, user_id=current_user.id)
    except DailyQuotaExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        )

    # 2. 按 seq 升序查历史并用流式专属提示词做预算裁剪（流式不带工具，extra_reserve_tokens=0；超预算推流前直接返 422）
    history = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.seq.asc())
    ).all()

    history_messages: list[ChatCompletionMessageParam] = [
        {"role": item.role, "content": item.content} for item in history
    ]

    try:
        messages, _ = build_chat_messages_with_budget(
            system_prompt=STREAM_CHAT_SYSTEM_PROMPT,
            history_messages=history_messages,
            user_content=data.content,
        )
    except ContextBudgetExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )

    # 3. 提前把后续要用的数据全部提取成纯 Python 基础值，绝不把旧 db 或 ORM 对象带进生成器，
    #    防止路由返回后旧 db 关闭，生成器延迟执行时访问 ORM 属性触发 DetachedInstanceError
    last_seq = history[-1].seq if history else 0
    user_seq = last_seq + 1
    assistant_seq = user_seq + 1
    user_content = data.content
    user_id = current_user.id

    # 显式提前结束前段只读事务并归还连接池，避免 FastAPI 等推流结束才释放 get_db 导致长占连接
    db.close()

    async def event_generator() -> AsyncIterator[str]:
        """异步消费上游模型流并逐帧推送 delta，结束或失败后开短事务落库与记账。"""
        reply_parts: list[str] = []
        start = time.perf_counter()
        stats = LlmStreamStats()

        # 4. 推流期间零数据库连接占用；出错先开短连接落 error 账单，再发 error 事件退出
        try:
            async for piece in stream_chat_reply(messages, stats):
                reply_parts.append(piece)
                yield format_sse({"type": "delta", "content": piece})
        except (RuntimeError, APIError) as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            with SessionLocal() as log_db:
                error_llm_call_log = LlmCallLog(
                    user_id=user_id,
                    session_id=session_id,
                    req_model=MODEL or "unconfigured",
                    res_model=stats.res_model,
                    status="error",
                    finish_reason=stats.finish_reason,
                    prompt_tokens=stats.prompt_tokens,
                    completion_tokens=stats.completion_tokens,
                    latency_ms=latency_ms,
                    error_message=f"{type(exc).__name__}: {exc}"[:500],
                )
                log_db.add(error_llm_call_log)
                log_db.commit()
            yield format_sse({"type": "error", "detail": "AI 模型调用失败"})
            return

        # 正常退出流循环后立刻计算整次耗时，供空正文或正常落库复用
        latency_ms = int((time.perf_counter() - start) * 1000)
        assistant_content = "".join(reply_parts)
        if assistant_content == "":
            # 先写完账单并归还数据库连接，再 yield error 帧，防止客户端立刻断连导致漏记账
            with SessionLocal() as log_db:
                error_llm_call_log = LlmCallLog(
                    user_id=user_id,
                    session_id=session_id,
                    req_model=MODEL or "unconfigured",
                    res_model=stats.res_model,
                    status="error",
                    finish_reason=stats.finish_reason,
                    prompt_tokens=stats.prompt_tokens,
                    completion_tokens=stats.completion_tokens,
                    latency_ms=latency_ms,
                    error_message="模型返回正文为空",
                )
                log_db.add(error_llm_call_log)
                log_db.commit()
            yield format_sse({"type": "error", "detail": "模型返回正文为空"})
            return

        # 5. 流正常结束后新开独立的毫秒级短事务：先 flush 拿到消息主键，再写入账单并退出 with 归还连接
        session_missing = False
        user_message_id = ""
        assistant_message_id = ""
        with SessionLocal() as write_db:
            # 必须用 write_db 重新查出归属于当前 Session 的会话对象，修改 updated_at 才会真正随 commit 落库
            write_session = write_db.scalar(
                select(ChatSession).where(
                    ChatSession.user_id == user_id,
                    ChatSession.id == session_id,
                )
            )
            if not write_session:
                # 推流期间会话被删除：消息无法落库，但模型已扣费，仍以 session_id=None 留存账单
                deleted_session_log = LlmCallLog(
                    user_id=user_id,
                    session_id=None,
                    req_model=MODEL or "unconfigured",
                    res_model=stats.res_model,
                    status="error",
                    finish_reason=stats.finish_reason,
                    prompt_tokens=stats.prompt_tokens,
                    completion_tokens=stats.completion_tokens,
                    latency_ms=latency_ms,
                    error_message="推流期间会话已被删除，消息未落库",
                )
                write_db.add(deleted_session_log)
                write_db.commit()
                session_missing = True
            else:
                user_message = ChatMessage(
                    session_id=session_id,
                    seq=user_seq,
                    role="user",
                    content=user_content,
                )
                assistant_message = ChatMessage(
                    session_id=session_id,
                    seq=assistant_seq,
                    role="assistant",
                    content=assistant_content,
                )

                write_db.add_all([user_message, assistant_message])
                write_db.flush()

                ok_llm_call_log = LlmCallLog(
                    user_id=user_id,
                    session_id=session_id,
                    assistant_message_id=assistant_message.id,
                    req_model=MODEL,
                    res_model=stats.res_model,
                    status="ok",
                    finish_reason=stats.finish_reason,
                    prompt_tokens=stats.prompt_tokens,
                    completion_tokens=stats.completion_tokens,
                    latency_ms=latency_ms,
                )

                write_db.add(ok_llm_call_log)
                write_session.updated_at = datetime.now(UTC)
                write_db.commit()

                # 退出 with 前先取出纯字符串 ID，避免在 with 块里 yield 拖延归还数据库连接
                user_message_id = user_message.id
                assistant_message_id = assistant_message.id

        if session_missing:
            yield format_sse({"type": "error", "detail": "会话不存在"})
            return

        # 6. 数据库连接已归还，最后推一条携带消息 ID 的 done 事件收尾
        yield format_sse(
            {
                "type": "done",
                "user_message_id": user_message_id,
                "assistant_message_id": assistant_message_id,
            }
        )

    # 外层路由保持 def 让前段同步查库进线程池，内部异步生成器由 Uvicorn 在事件循环里驱动
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get(
    "/llm-logs",
    response_model=LlmCallLogListPublic,
    status_code=status.HTTP_200_OK,
)
def get_llm_logs(
    query: Annotated[NoQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """查询当前用户的 LLM 调用流水，按创建时间倒序、主键升序稳定排列。"""
    llm_logs = db.scalars(
        select(LlmCallLog)
        .where(LlmCallLog.user_id == current_user.id)
        .order_by(LlmCallLog.created_at.desc(), LlmCallLog.id.asc())
    ).all()

    return {"items": llm_logs}
