from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Book, BookshelfEntry, EntryTag, Tag, User
from app.schemas import (
    BookPublic,
    EntryCreate,
    EntryListPublic,
    EntryListQuery,
    EntryPublic,
    EntryUpdate,
    NoQuery,
    TagPublic,
)

router = APIRouter(prefix="/api/v2", tags=["entries"])


@router.post(
    "/entries",
    response_model=EntryPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_entries(
    query: Annotated[NoQuery, Query()],
    data: Annotated[EntryCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """向当前用户的书架添加一本书，共享书目表并发安全复用。"""
    # 1. 并发安全复用共享书目表 books（按 (title, author) 唯一）：
    #    不能用“先 SELECT 再 INSERT”，否则两个用户同时加同一本新书时第二个会撞唯一约束报错
    #    用 PostgreSQL 的 ON CONFLICT DO NOTHING 原子尝试插入（已存在就静默跳过），紧接着再 SELECT 一定能稳稳拿到 book
    db.execute(
        pg_insert(Book)
        .values(title=data.title, author=data.author)
        .on_conflict_do_nothing(index_elements=["title", "author"])
    )

    book = db.scalar(
        select(Book).where(Book.title == data.title, Book.author == data.author)
    )

    # 2. 创建当前用户的个人书架记录并提交：
    #    同一用户不能重复收藏同一本书（UNIQUE(user_id, book_id)），撞上 23505 时必须先 rollback 再转 409
    book_shelf_entry = BookshelfEntry(
        user_id=current_user.id,
        book_id=book.id,
        status=data.status,
        rating=data.rating,
        started_at=data.started_at,
        finished_at=data.finished_at,
    )

    db.add(book_shelf_entry)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该书已在书架中",
            )
        else:
            raise

    # 3. 拼装新创建的书架详情返回（新建记录尚未关联标签）
    return EntryPublic(
        entry_id=book_shelf_entry.id,
        book=BookPublic.model_validate(book),
        status=book_shelf_entry.status,
        rating=book_shelf_entry.rating,
        started_at=book_shelf_entry.started_at,
        finished_at=book_shelf_entry.finished_at,
        tags=[],
        created_at=book_shelf_entry.created_at,
        updated_at=book_shelf_entry.updated_at,
    )


@router.get(
    "/entries/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def get_entry(
    query: Annotated[NoQuery, Query()],
    entry_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """查询当前用户单条书架记录的详情（含书目信息与关联标签）。"""
    # 1. 连表查出书架记录和对应书目，同时锁定当前用户归属
    row = db.execute(
        select(BookshelfEntry, Book)
        .join(Book, BookshelfEntry.book_id == Book.id)
        .where(BookshelfEntry.id == entry_id, BookshelfEntry.user_id == current_user.id)
    ).one_or_none()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    (book_shelf_entry, book) = row

    # 2. 查询该记录关联的标签（附加 Tag.user_id 纵深防御，按创建时间与 ID 升序）
    tags_result = db.scalars(
        select(Tag)
        .join(EntryTag, EntryTag.tag_id == Tag.id)
        .where(EntryTag.entry_id == book_shelf_entry.id, Tag.user_id == current_user.id)
        .order_by(Tag.created_at.asc(), Tag.id.asc())
    ).all()

    tags = [TagPublic.model_validate(tag) for tag in tags_result]

    # 3. 组装详情响应返回
    return EntryPublic(
        entry_id=book_shelf_entry.id,
        book=BookPublic.model_validate(book),
        status=book_shelf_entry.status,
        rating=book_shelf_entry.rating,
        started_at=book_shelf_entry.started_at,
        finished_at=book_shelf_entry.finished_at,
        tags=tags,
        created_at=book_shelf_entry.created_at,
        updated_at=book_shelf_entry.updated_at,
    )


@router.delete(
    "/entries/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_entry(
    query: Annotated[NoQuery, Query()],
    entry_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """删除当前用户的指定书架记录，保留共享书目和用户标签。"""
    # 1. 校验书架记录存在且属于当前用户
    existing_book_shelf_entry = db.scalar(
        select(BookshelfEntry).where(
            BookshelfEntry.id == entry_id, BookshelfEntry.user_id == current_user.id
        )
    )

    if not existing_book_shelf_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    # 2. 删除记录并提交，entry_tags 中的关联行由数据库 CASCADE 清理
    db.delete(existing_book_shelf_entry)

    db.commit()


@router.patch(
    "/entries/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def update_entry(
    query: Annotated[NoQuery, Query()],
    entry_id: Annotated[str, Path()],
    data: Annotated[EntryUpdate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """局部更新当前用户的书架记录，仅在字段真实变更时刷新 updated_at。"""
    # 1. 连表查询书架记录与书目并校验归属
    row = db.execute(
        select(BookshelfEntry, Book)
        .join(Book, BookshelfEntry.book_id == Book.id)
        .where(BookshelfEntry.id == entry_id, BookshelfEntry.user_id == current_user.id)
    ).one_or_none()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    (book_shelf_entry, book) = row

    # 2. 局部更新核心技巧（MISSING 哨兵 + exclude_unset=True）：
    #    - 客户端传 {} 时 updates 为 {}（什么都不改）；传 {"rating": null} 时 updates 为 {"rating": None}（显式清空评分）
    #    - 跨字段日期校验必须把“本次传的新值”和“数据库里原来的旧值”合并后再比对，防止单改 started_at 导致它晚于旧 finished_at
    updates = data.model_dump(exclude_unset=True)

    new_started_at = updates.get("started_at", book_shelf_entry.started_at)

    new_finished_at = updates.get("finished_at", book_shelf_entry.finished_at)

    if (
        new_started_at is not None
        and new_finished_at is not None
        and new_started_at > new_finished_at
    ):
        # 保持与 Pydantic 校验一致的数组形 detail 结构，便于前端统一解析 422 提示
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=[
                {
                    "loc": ["body"],
                    "msg": "开始日期不能晚于结束日期",
                    "type": "value_error",
                }
            ],
        )

    # 3. 逐项比对新旧值，只有至少 1 个字段真实发生变化时才刷新 updated_at 并提交（空 PATCH 或同值 PATCH 不刷时间）
    changed = False
    for field, value in updates.items():
        if getattr(book_shelf_entry, field) != value:
            setattr(book_shelf_entry, field, value)
            changed = True

    if changed:
        book_shelf_entry.updated_at = datetime.now(UTC)
        db.commit()

    # 4. 查回当前关联标签并组装最新详情返回
    tags_result = db.scalars(
        select(Tag)
        .join(EntryTag, EntryTag.tag_id == Tag.id)
        .where(EntryTag.entry_id == book_shelf_entry.id, Tag.user_id == current_user.id)
        .order_by(Tag.created_at.asc(), Tag.id.asc())
    ).all()

    tags = [TagPublic.model_validate(tag) for tag in tags_result]

    return EntryPublic(
        entry_id=book_shelf_entry.id,
        book=BookPublic.model_validate(book),
        status=book_shelf_entry.status,
        rating=book_shelf_entry.rating,
        started_at=book_shelf_entry.started_at,
        finished_at=book_shelf_entry.finished_at,
        tags=tags,
        created_at=book_shelf_entry.created_at,
        updated_at=book_shelf_entry.updated_at,
    )


@router.put(
    "/entries/{entry_id}/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def update_entry_tag(
    query: Annotated[NoQuery, Query()],
    entry_id: Annotated[str, Path()],
    tag_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """给当前用户的书架记录打上标签，重复关联返回 409。"""
    # 1. 双归属校验：必须同时确认书架记录和标签都归属当前用户，防止攻击者把“自己的书架”和“别人的标签”拼在一起
    book_shelf_entry = db.scalar(
        select(BookshelfEntry).where(
            BookshelfEntry.user_id == current_user.id, BookshelfEntry.id == entry_id
        )
    )

    if not book_shelf_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="书架记录不存在"
        )

    tag = db.scalar(select(Tag).where(Tag.user_id == current_user.id, Tag.id == tag_id))

    if not tag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="标签不存在")

    # 2. 写入关联表，联合主键冲突时回滚转 409
    entry_tag = EntryTag(entry_id=book_shelf_entry.id, tag_id=tag.id)

    db.add(entry_tag)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="标签已关联",
            )
        else:
            raise


@router.delete(
    "/entries/{entry_id}/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_entry_tag(
    query: Annotated[NoQuery, Query()],
    entry_id: Annotated[str, Path()],
    tag_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """取消书架记录与标签的关联，记录/标签/关联不存在均返回对应 404。"""
    # 1. 双归属校验：必须同时确认书架记录和标签都归属当前用户，防止攻击者把“自己的书架”和“别人的标签”拼在一起
    book_shelf_entry = db.scalar(
        select(BookshelfEntry).where(
            BookshelfEntry.user_id == current_user.id, BookshelfEntry.id == entry_id
        )
    )

    if not book_shelf_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="书架记录不存在"
        )

    tag = db.scalar(select(Tag).where(Tag.user_id == current_user.id, Tag.id == tag_id))

    if not tag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="标签不存在")

    # 2. 查找现有绑定关系并删除提交
    entry_tag = db.scalar(
        select(EntryTag).where(
            EntryTag.tag_id == tag.id, EntryTag.entry_id == book_shelf_entry.id
        )
    )

    if not entry_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签关联不存在",
        )

    db.delete(entry_tag)

    db.commit()


@router.get(
    "/entries",
    response_model=EntryListPublic,
    status_code=status.HTTP_200_OK,
)
def get_entries(
    query: Annotated[EntryListQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """分页查询当前用户的书架列表，支持状态、标签、字面搜索与排序。"""
    # 1. 若按 tag_id 筛选，先校验该标签存在且属于当前用户，否则返回 404
    if query.tag_id is not None:
        tag = db.scalar(
            select(Tag).where(Tag.id == query.tag_id, Tag.user_id == current_user.id)
        )
        if not tag:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标签不存在",
            )

    # 2. 拼装基础过滤查询，供 total 统计和当前页分页共用
    base_stmt = (
        select(BookshelfEntry, Book)
        .join(Book, BookshelfEntry.book_id == Book.id)
        .where(BookshelfEntry.user_id == current_user.id)
    )

    if query.status is not None:
        base_stmt = base_stmt.where(BookshelfEntry.status == query.status)

    if query.tag_id is not None:
        base_stmt = base_stmt.join(
            EntryTag, EntryTag.entry_id == BookshelfEntry.id
        ).where(EntryTag.tag_id == query.tag_id)

    if query.q is not None:
        # autoescape=True 会把用户输入的 %、_、\ 自动转义成普通字面字符，防止搜 "100%" 把所有书都匹配出来
        base_stmt = base_stmt.where(
            or_(
                Book.title.contains(query.q, autoescape=True),
                Book.author.contains(query.q, autoescape=True),
            )
        )

    # 3. 在过滤后、分页（offset/limit）前通过 subquery 统计命中总条数 total：
    #    如果用 len(rows) 只会算到当前页条数（比如 20），前端就没法知道一共有几页
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    # 4. 确定性排序并截取当前页：
    #    同时间创建的多条记录若只按 created_at 排，翻页可能重复或漏行；追加主键 id 升序打破并列保证顺序稳定
    if query.sort == "created_at_asc":
        order_clauses = (BookshelfEntry.created_at.asc(), BookshelfEntry.id.asc())
    else:
        order_clauses = (BookshelfEntry.created_at.desc(), BookshelfEntry.id.asc())

    rows = db.execute(
        base_stmt.order_by(*order_clauses).offset(query.offset).limit(query.limit)
    ).all()

    # 5. 批量 IN 一次性查出本页所有书架记录的关联标签，再按 entry_id 分组成字典（防 N+1 查询）：
    #    如果在 for 循环里对每本书单独查一次标签，一页 20 本书就会发 1 + 20 = 21 条 SQL；批量 IN 固定只需 1 条 SQL
    entry_ids = [entry.id for (entry, _) in rows]
    tags_by_entry: dict[str, list[TagPublic]] = {}

    if entry_ids:
        tag_rows = db.execute(
            select(EntryTag.entry_id, Tag)
            .join(Tag, EntryTag.tag_id == Tag.id)
            .where(EntryTag.entry_id.in_(entry_ids), Tag.user_id == current_user.id)
            .order_by(Tag.created_at.asc(), Tag.id.asc())
        ).all()

        for entry_id, tag in tag_rows:
            if entry_id not in tags_by_entry:
                tags_by_entry[entry_id] = []
            tags_by_entry[entry_id].append(TagPublic.model_validate(tag))

    # 6. 组装分页结果返回
    items = [
        EntryPublic(
            entry_id=entry.id,
            book=BookPublic.model_validate(book),
            status=entry.status,
            rating=entry.rating,
            started_at=entry.started_at,
            finished_at=entry.finished_at,
            tags=tags_by_entry.get(entry.id, []),
            created_at=entry.created_at,
            updated_at=entry.updated_at,
        )
        for entry, book in rows
    ]

    return EntryListPublic(
        items=items,
        total=total,
        offset=query.offset,
        limit=query.limit,
    )
