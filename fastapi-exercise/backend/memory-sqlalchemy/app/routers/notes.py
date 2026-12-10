import json
import time
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from openai import APIError
from pydantic import ValidationError
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.config import MODEL
from app.deps import get_current_user, get_db
from app.models import BookshelfEntry, LlmCallLog, ReadingNote, User, Document
from app.prompts import build_note_extract_messages
from app.schemas import (
    NoQuery,
    NoteCreate,
    NoteExtractData,
    NoteExtractPublic,
    NoteIndexPublic,
    NoteListPublic,
    NoteListQuery,
    NotePublic,
    NoteUpdate,
)
from app.services.llm import generate_chat_reply
from app.services.quota import DailyQuotaExceededError, check_daily_llm_quota
from app.services.rag import index_reading_note

# 结构化提取最大尝试次数：1 次首次调用 + 最多 2 次错误回传重试，防止死循环烧预算
MAX_ATTEMPTS = 3

router = APIRouter(prefix="/api/v2", tags=["notes"])


@router.post(
    "/notes",
    response_model=NotePublic,
    status_code=status.HTTP_201_CREATED,
)
def create_note(
    query: Annotated[NoQuery, Query()],
    data: Annotated[NoteCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """为当前登录用户创建长篇读书笔记，可选关联自己的书架记录。"""
    # 1. 若传入 entry_id，先校验该书架记录存在且归属当前用户
    if data.entry_id is not None:
        existing_book_shelf_entry = db.scalar(
            select(BookshelfEntry).where(
                BookshelfEntry.id == data.entry_id,
                BookshelfEntry.user_id == current_user.id,
            )
        )
        if not existing_book_shelf_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书架记录不存在",
            )

    # 2. 绑定当前用户归属并写入数据库
    note = ReadingNote(
        user_id=current_user.id,
        entry_id=data.entry_id,
        title=data.title,
        content=data.content,
    )

    db.add(note)
    db.commit()

    # 3. 返回 ORM 实例，由 NotePublic 映射 note_id 并过滤 user_id
    return note


@router.get(
    "/notes/{note_id}",
    response_model=NotePublic,
    status_code=status.HTTP_200_OK,
)
def get_note(
    query: Annotated[NoQuery, Query()],
    note_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """返回当前登录用户指定的单篇读书笔记详情。"""
    # 1. 同时按 id 和 user_id 查询，避免暴露他人笔记存在性
    existing_note = db.scalar(
        select(ReadingNote).where(
            ReadingNote.id == note_id, ReadingNote.user_id == current_user.id
        )
    )

    if not existing_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )

    # 2. 返回 ORM 实例交由 NotePublic 序列化
    return existing_note


@router.get(
    "/notes",
    response_model=NoteListPublic,
    status_code=status.HTTP_200_OK,
)
def get_notes(
    query: Annotated[NoteListQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """分页查询当前用户的读书笔记，支持按书架筛选、字面搜索与排序。"""
    # 1. 若按 entry_id 筛选，先确认该书架记录存在且属于当前用户
    if query.entry_id is not None:
        existing_book_shelf_entry = db.scalar(
            select(BookshelfEntry).where(
                BookshelfEntry.id == query.entry_id,
                BookshelfEntry.user_id == current_user.id,
            )
        )
        if not existing_book_shelf_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书架记录不存在",
            )

    # 2. 构造基础过滤查询，供统计 total 和截取当前页共用
    base_stmt = select(ReadingNote).where(ReadingNote.user_id == current_user.id)

    if query.entry_id is not None:
        base_stmt = base_stmt.where(ReadingNote.entry_id == query.entry_id)

    if query.q is not None:
        # autoescape=True 把 %、_、\ 转义成普通字面字符，防止搜索关键词被当成 SQL LIKE 通配符
        base_stmt = base_stmt.where(
            or_(
                ReadingNote.title.contains(query.q, autoescape=True),
                ReadingNote.content.contains(query.q, autoescape=True),
            )
        )

    # 3. 过滤后、分页（offset/limit）前通过子查询统计命中总条数，供前端计算总页数
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    # 4. 确定性排序并截取当前页（时间相同时固定按 id 升序）
    if query.sort == "created_at_asc":
        order_clauses = (ReadingNote.created_at.asc(), ReadingNote.id.asc())
    else:
        order_clauses = (ReadingNote.created_at.desc(), ReadingNote.id.asc())

    rows = db.scalars(
        base_stmt.order_by(*order_clauses).offset(query.offset).limit(query.limit)
    ).all()

    # 5. 将 ORM 实例转为 NotePublic 并封装分页结构返回
    items = [
        NotePublic(
            id=item.id,
            entry_id=item.entry_id,
            title=item.title,
            content=item.content,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        for item in rows
    ]

    return NoteListPublic(
        items=items,
        total=total,
        offset=query.offset,
        limit=query.limit,
    )


@router.patch(
    "/notes/{note_id}",
    response_model=NotePublic,
    status_code=status.HTTP_200_OK,
)
def update_note(
    query: Annotated[NoQuery, Query()],
    note_id: Annotated[str, Path()],
    data: Annotated[NoteUpdate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """局部更新当前用户的指定读书笔记，支持改绑或显式传 null 解绑书架记录。"""
    # 1. 同时校验 note_id 与 user_id，防止越权修改他人笔记
    existing_note = db.scalar(
        select(ReadingNote).where(
            ReadingNote.id == note_id, ReadingNote.user_id == current_user.id
        )
    )

    if not existing_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )

    # 2. 用 exclude_unset=True 只取出客户端显式传了的字段（配合 NoteUpdate 的 MISSING 哨兵区分三态）：
    #    - 没传 entry_id：updates 里没有 "entry_id"，保持原关联不动
    #    - 传 {"entry_id": null}：updates["entry_id"] 为 None，解除与书架记录的关联
    #    - 传 {"entry_id": "新ID"}：先校验新书架记录存在且归属当前用户，防止越权挂到别人书架上
    updates = data.model_dump(exclude_unset=True)

    if "entry_id" in updates and updates["entry_id"] is not None:
        existing_book_shelf_entry = db.scalar(
            select(BookshelfEntry).where(
                BookshelfEntry.id == updates["entry_id"],
                BookshelfEntry.user_id == current_user.id,
            )
        )
        if not existing_book_shelf_entry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书架记录不存在",
            )

    # 3. 逐项比对新旧值，只有至少 1 个字段真实变更时才刷新 updated_at 并提交（空 PATCH / 同值 PATCH 不改时间）
    changed = False
    for field, value in updates.items():
        if getattr(existing_note, field) != value:
            setattr(existing_note, field, value)
            changed = True

    if changed:
        existing_note.updated_at = datetime.now(UTC)
        db.commit()

    return existing_note


@router.delete(
    "/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_note(
    query: Annotated[NoQuery, Query()],
    note_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """删除当前用户的指定读书笔记，不影响关联的书架记录。"""
    # 1. 同时校验 note_id 与 user_id，避免越权删他人笔记或返 403 暴露存在性
    existing_note = db.scalar(
        select(ReadingNote).where(
            ReadingNote.id == note_id, ReadingNote.user_id == current_user.id
        )
    )

    if not existing_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )

    # 2. 删除笔记并提交（仅删除笔记本身，不会伤及关联的书架记录和书目）
    db.delete(existing_note)

    # rag 新增：因为 documents.source_id 是多态来源列，没有外键指到 reading_notes.id，所以删笔记不会自动删 documents，需要此处手动删除
    db.execute(
        delete(Document).where(
            Document.user_id == current_user.id,
            Document.source_type == "reading_note",
            Document.source_id == note_id,
        )
    )

    db.commit()


@router.post(
    "/notes/{note_id}/extract",
    response_model=NoteExtractPublic,
    status_code=status.HTTP_200_OK,
)
def extract_note(
    query: Annotated[NoQuery, Query()],
    note_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """从当前用户的指定读书笔记提取结构化书摘，经 Pydantic 校验并支持有限次错误回传重试。"""
    # 1. 同时校验笔记 ID 与用户归属，避免越权读取他人笔记
    existing_note = db.scalar(
        select(ReadingNote).where(
            ReadingNote.user_id == current_user.id, ReadingNote.id == note_id
        )
    )

    if not existing_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )

    # 2. 检查当前用户今日调用配额：必须放在 404 校验之后（不向越权探测暴露配额），调模型之前（超限直接 429 零扣费）
    try:
        check_daily_llm_quota(db=db, user_id=current_user.id)
    except DailyQuotaExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        )

    # 3. 导出 Pydantic JSON Schema 并拼装防注入初始消息：规则放 system，原始笔记用 <note_content> 定界放 user
    schema_json = json.dumps(NoteExtractData.model_json_schema(), ensure_ascii=False)

    messages = build_note_extract_messages(
        title=existing_note.title,
        content=existing_note.content,
        schema_json=schema_json,
    )

    # 4. 在上限（最多 3 次：首次 + 2 次自纠）内循环调用模型：
    #    - 上游网络/鉴权故障（RuntimeError/APIError）：立刻记 1 笔 error 账单并返回 502，不继续烧重试
    #    - 模型返回脏 JSON 或缺字段（ValidationError）：记下本次真实消耗的 error 账单，再把报错拼回上下文让模型定向修正
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.perf_counter()

        try:
            llm_reply = generate_chat_reply(
                messages=messages, response_format={"type": "json_object"}
            )

        except (RuntimeError, APIError) as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            error_llm_call_log = LlmCallLog(
                user_id=current_user.id,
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

        # 4. 用 Pydantic 一步反序列化并严格校验；无论成败都将本次真实 token 与耗时独立落账
        try:
            extract_data = NoteExtractData.model_validate_json(llm_reply.content)

            ok_llm_call_log = LlmCallLog(
                user_id=current_user.id,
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

            return NoteExtractPublic(
                note_id=note_id, extract=extract_data, attempts=attempt
            )

        except ValidationError as exc:
            error_llm_call_log = LlmCallLog(
                user_id=current_user.id,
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

            # 还有重试额度时，把模型刚才的错答与校验报错拼回上下文，让模型按报错定向修正
            if attempt < MAX_ATTEMPTS:
                messages.append({"role": "assistant", "content": llm_reply.content})
                messages.append(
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


@router.post(
    "/notes/{note_id}/index",
    response_model=NoteIndexPublic,
    status_code=status.HTTP_200_OK,
)
def index_note(
    query: Annotated[NoQuery, Query()],
    note_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """将当前用户的指定读书笔记切块、向量化并增量写入知识库。"""
    # 1. 同时校验笔记 ID 与用户归属，防止越权给他人笔记建索引或暴露笔记存在性
    existing_note = db.scalar(
        select(ReadingNote).where(
            ReadingNote.user_id == current_user.id, ReadingNote.id == note_id
        )
    )

    if not existing_note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )

    # 2. 调用入库服务：内容/维度校验失败返 422，上游 Embedding 网关故障或漏配返 502（异常时先 rollback 清理事务）
    try:
        index_note_result = index_reading_note(db=db, note=existing_note)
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

    # 3. 显式构造响应模型（Python 的 ** 解包只支持 dict，不能像 JS 一样直接展开 @dataclass 实例）；
    #    note_id 直接用路径参数，避免读取已被 index_reading_note 结束事务而过期的 existing_note.id
    return NoteIndexPublic(
        note_id=note_id,
        document_id=index_note_result.document_id,
        active_version=index_note_result.active_version,
        chunk_count=index_note_result.chunk_count,
        status=index_note_result.status,
    )
