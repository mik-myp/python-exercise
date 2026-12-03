from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import BookshelfEntry, ReadingNote, User
from app.schemas import (
    NoQuery,
    NoteCreate,
    NotePublic,
    NoteListPublic,
    NoteListQuery,
    NoteUpdate,
)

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
        base_stmt = base_stmt.where(
            or_(
                ReadingNote.title.contains(query.q, autoescape=True),
                ReadingNote.content.contains(query.q, autoescape=True),
            )
        )

    # 3. 过滤后、分页前通过子查询统计命中总条数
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

    db.delete(existing_note)

    db.commit()
