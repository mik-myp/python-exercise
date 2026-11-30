from datetime import UTC, datetime
from typing import Annotated

from fastapi import Body, Depends, FastAPI, HTTPException, Path, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Book, BookshelfEntry, EntryTag, Tag, User
from app.schemas import (
    AccessToken,
    BookPublic,
    EntryCreate,
    EntryListPublic,
    EntryListQuery,
    EntryPublic,
    EntryUpdate,
    LoginInput,
    NoQuery,
    TagCreate,
    TagPublic,
    TagUpdate,
    UserCreate,
    UserPublic,
)
from app.security import (
    ACCESS_TOKEN_SECONDS,
    authenticate_user,
    create_access_token,
    find_user_by_username,
    hash_password,
)

app = FastAPI(title="Memory v2")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """返回校验错误，但不回显被拒绝的输入值。"""
    # 只保留位置、原因与类型，剥离 input 防止把密码原文写进 422 响应
    sanitized_errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse({"detail": sanitized_errors}, status_code=422)


@app.get(
    "/api/v2/health",
    status_code=status.HTTP_200_OK,
)
def check_health(
    query: Annotated[NoQuery, Query()],
):
    """健康检查：确认应用可正常响应，不耦合数据库查询。"""
    return {"status": "ok", "version": "v2"}


@app.post(
    "/api/v2/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    query: Annotated[NoQuery, Query()],
    data: Annotated[UserCreate, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """注册新用户；公开响应由 UserPublic 自动过滤密码哈希。"""
    # 1. 先查一次用户名，普通重复直接返回 409，省去白跑 Argon2 哈希
    existing_user = find_user_by_username(db, data.username)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    # 2. 对明文密码做单向加盐哈希，再构造用户对象
    password_hash = hash_password(data.password)

    user = User(username=data.username, password_hash=password_hash)

    # 3. 写入数据库；并发撞上唯一约束（23505）时先回滚再转 409
    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="用户名已存在",
            )
        else:
            raise

    # 4. 返回 ORM 实例，交由 UserPublic 按属性序列化
    return user


@app.post(
    "/api/v2/auth/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
)
def login(
    query: Annotated[NoQuery, Query()],
    data: Annotated[LoginInput, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """校验用户名与密码，通过后签发短期 Bearer JWT。"""
    # 1. 验证凭据，失败时内部统一抛出 401
    existing_user = authenticate_user(db, data.username, data.password)

    # 2. 用用户 ID 签发访问令牌并按契约结构返回
    token = create_access_token(existing_user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_SECONDS,
    }


@app.get(
    "/api/v2/users/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
def get_current_user_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    query: Annotated[NoQuery, Query()],
):
    """返回当前登录用户的公开资料。"""
    # 认证和查库已由 get_current_user 依赖完成，这里直接交由响应模型过滤输出
    return current_user


@app.post(
    "/api/v2/tags",
    response_model=TagPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_tag(
    query: Annotated[NoQuery, Query()],
    data: Annotated[TagCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """为当前登录用户创建个人标签。"""
    # 1. 绑定当前登录用户归属，构造标签对象
    tag = Tag(user_id=current_user.id, name=data.name)

    # 2. 写入数据库；同用户重名触发唯一约束（23505）时先回滚再转 409
    db.add(tag)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="标签名称已存在",
            )
        else:
            raise

    # 3. 返回 ORM 实例，交由 TagPublic 映射 tag_id 并过滤 user_id
    return tag


@app.get(
    "/api/v2/tags",
    response_model=list[TagPublic],
    status_code=status.HTTP_200_OK,
)
def get_tags(
    query: Annotated[NoQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """按创建时间和 ID 升序返回当前用户的全部标签。"""
    # 只在数据库层查询当前用户的标签，用 (created_at, id) 保证排序确定
    return db.scalars(
        select(Tag)
        .where(Tag.user_id == current_user.id)
        .order_by(Tag.created_at.asc(), Tag.id.asc())
    ).all()


@app.patch(
    "/api/v2/tags/{tag_id}",
    response_model=TagPublic,
    status_code=status.HTTP_200_OK,
)
def update_tag(
    query: Annotated[NoQuery, Query()],
    tag_id: Annotated[str, Path()],
    data: Annotated[TagUpdate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """重命名当前用户的指定标签，同名直接幂等返回，重名返回 409。"""
    # 1. 同时按 id 和 user_id 查询，避免暴露他人标签的存在
    existing_tag = db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )

    if not existing_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签不存在",
        )

    # 2. 名称未变时直接返回，避免无意义写库
    if existing_tag.name == data.name:
        return existing_tag

    # 3. 更新名称并提交，唯一约束冲突时回滚转 409
    existing_tag.name = data.name

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="标签名称已存在",
            )
        else:
            raise

    return existing_tag


@app.delete(
    "/api/v2/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tag(
    query: Annotated[NoQuery, Query()],
    tag_id: Annotated[str, Path()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """删除当前用户的指定标签，并由外键级联清理关联表记录。"""
    # 1. 校验标签存在且属于当前用户
    existing_tag = db.scalar(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )

    if not existing_tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标签不存在",
        )

    # 2. 删除标签并提交，entry_tags 中的关联行由数据库 CASCADE 自动清理
    db.delete(existing_tag)

    db.commit()


@app.post(
    "/api/v2/entries",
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
    # 1. 用 ON CONFLICT DO NOTHING 原子复用共享书目，避免并发重复插入报错
    db.execute(
        pg_insert(Book)
        .values(title=data.title, author=data.author)
        .on_conflict_do_nothing(index_elements=["title", "author"])
    )

    book = db.scalar(
        select(Book).where(Book.title == data.title, Book.author == data.author)
    )

    # 2. 创建当前用户的书架记录并提交，同一用户重复添加同一本书转 409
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


@app.get(
    "/api/v2/entries/{entry_id}",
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


@app.delete(
    "/api/v2/entries/{entry_id}",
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


@app.patch(
    "/api/v2/entries/{entry_id}",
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

    # 2. 仅提取客户端显式传入的字段，与原值合并后校验日期顺序
    updates = data.model_dump(exclude_unset=True)

    new_started_at = updates.get("started_at", book_shelf_entry.started_at)

    new_finished_at = updates.get("finished_at", book_shelf_entry.finished_at)

    if (
        new_started_at is not None
        and new_finished_at is not None
        and new_started_at > new_finished_at
    ):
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

    # 3. 逐项比对并写入变化字段，有实际修改时才更新 updated_at 并提交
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


@app.put(
    "/api/v2/entries/{entry_id}/tags/{tag_id}",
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
    # 1. 双归属校验：书架记录与标签都必须存在且属于当前用户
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


@app.delete(
    "/api/v2/entries/{entry_id}/tags/{tag_id}",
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
    # 1. 双归属校验：书架记录与标签都必须存在且属于当前用户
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


@app.get(
    "/api/v2/entries",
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
        base_stmt = base_stmt.where(
            or_(
                Book.title.contains(query.q, autoescape=True),
                Book.author.contains(query.q, autoescape=True),
            )
        )

    # 3. 在过滤后、分页前统计总条数 total
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    # 4. 按确定性规则排序并截取当前页（时间相同时固定按 entry_id 升序）
    if query.sort == "created_at_asc":
        order_clauses = (BookshelfEntry.created_at.asc(), BookshelfEntry.id.asc())
    else:
        order_clauses = (BookshelfEntry.created_at.desc(), BookshelfEntry.id.asc())

    rows = db.execute(
        base_stmt.order_by(*order_clauses).offset(query.offset).limit(query.limit)
    ).all()

    # 5. 一次批量查询本页全部书架记录的关联标签，并按 entry_id 分组（防 N+1）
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
