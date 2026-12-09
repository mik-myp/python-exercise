# Memory v2 · 27：`reading_notes` 列表分页、筛选与字面搜索

最近更新：2026-12-09

这一步为长篇读书笔记补上列表接口 `GET /api/v2/notes`，把**单表动态筛选、`subquery` 统计总数、`contains(..., autoescape=True)` 字面搜索、确定性排序与分页**一次独立写全。

---

## 1. 列表查询与响应模型（[app/schemas.py](../app/schemas.py)）

与书架列表保持一致的分页与排序契约：

```python
# 用 Literal 锁死排序白名单，避免前端传任意字段名导致动态拼接排序风险
NoteSort = Literal["created_at_desc", "created_at_asc"]


class NoteListPublic(BaseModel):
    """读书笔记列表的分页响应结构。"""

    items: list[NotePublic]
    total: int
    offset: int
    limit: int


class NoteListQuery(ForbidBaseModel):
    """校验读书笔记列表的分页、书架筛选、搜索与排序参数。"""

    # 继承 ForbidBaseModel：多传未声明查询参数（如 ?foo=1）直接 422 拒收
    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=100)] = 20
    # 搜索关键词可选；一旦传了，去空白后至少 1 个字符（拦掉 ?q=%20%20 这类纯空格）
    q: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
        ]
        | None
    ) = None
    entry_id: str | None = None
    sort: NoteSort = "created_at_desc"
```

---

## 2. 为什么必须“先复用 `base_stmt` 算 `total`，再切当前页”？

拿 5 条极小假数据手算一遍，立刻明白 `base_stmt.subquery()` 在分页里的位置有多关键：

```text
当前用户共有 5 篇笔记，其中 3 篇包含关键词 "Python"：
  n1("Python 笔记1")、n2("Python 笔记2")、n3("Python 笔记3")、n4("SQL 笔记")、n5("Docker 笔记")

前端请求第 1 页：GET /api/v2/notes?q=Python&offset=0&limit=2

  1. 拼好基础过滤语句 base_stmt（WHERE user_id = 当前用户 AND 命中 "Python"）
     ──▶ 命中集合为 [n1, n2, n3]（共 3 条，注意此时还没加 offset/limit！）
  2. 算 total：SELECT count(*) FROM (base_stmt)
     ──▶ total = 3（既不是全表的 5，也不是当前页截出来的 2！）
  3. 同一份 base_stmt 再拼 order_by + offset(0) + limit(2)
     ──▶ items = [n3, n2]（按最新在前取前 2 条）
  4. 返回 {"items": [n3, n2], "total": 3, "offset": 0, "limit": 2}
     ──▶ 前端拿到 total=3, limit=2，就能正确渲染“共 2 页”的分页器
```

如果把 `offset/limit` 错写进 `base_stmt`，算出来的 `total` 永远不会超过 `limit`（比如永远是 2），前端分页器就彻底废了。

---

## 3. 列表路由实现（[app/routers/notes.py](../app/routers/notes.py)）

因为只查单张表 `ReadingNote`（不需要连 `Book` 表，也没有多对多标签的 N+1 问题），整段查询非常清爽（增量追加到 [app/routers/notes.py](../app/routers/notes.py)）：

```python
# ...（前序 create_note、get_note 省略）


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
    # 1. 若按 entry_id 筛选，先确认该书架记录存在且归属当前用户：
    #    查不到直接抛 404，而不是悄悄返回空列表（防止混淆“真没写笔记”与“书架 ID 不存在/属于别人”）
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

    # 2. 构造基础过滤查询 base_stmt（只拼 WHERE 条件，不加排序和分页），供统计 total 和截取当前页共用
    base_stmt = select(ReadingNote).where(ReadingNote.user_id == current_user.id)

    if query.entry_id is not None:
        base_stmt = base_stmt.where(ReadingNote.entry_id == query.entry_id)

    if query.q is not None:
        # autoescape=True 会把 %、_、\ 自动转义成普通字面字符：
        # 否则用户输入 ?q=% 时，SQL LIKE '%%%' 会把所有笔记全都搜出来！
        base_stmt = base_stmt.where(
            or_(
                ReadingNote.title.contains(query.q, autoescape=True),
                ReadingNote.content.contains(query.q, autoescape=True),
            )
        )

    # 3. 过滤后、分页（offset/limit）前通过子查询统计命中总条数，供前端计算总页数
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    # 4. 确定性排序并截取当前页：主排序字段 created_at 相同时，固定按 id 升序兜底，防止翻页重复或漏条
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
```

---

## 4. 两个容易忽略的细节

### 1. ORM 列表转 Pydantic 的两种等价写法

`NotePublic` 开启了 `from_attributes=True`，并且 `note_id` 配了 `validation_alias="id"`，所以手动传 `id=item.id` 或直接调用 `model_validate` 都能工作：

```python
# 显式逐字段构造（直观，依赖 validation_alias="id" 接住 id）
items = [NotePublic(id=item.id, entry_id=item.entry_id, ...) for item in rows]

# 更精简的写法：直接从 ORM 属性批量校验转换
items = [NotePublic.model_validate(item) for item in rows]
```

### 2. 为什么不能省略 `id.asc()` 次排序键

如果同一秒（或同一事务）内连续创建多篇笔记，它们的 `created_at` 可能完全相同。仅按 `created_at DESC` 排序时，PostgreSQL 对时间相同的行不保证稳定顺序，翻页（`offset=0, limit=2` → `offset=2, limit=2`）可能出现重复或漏条。加上 `ReadingNote.id.asc()` 后，任意时刻的排序结果都完全确定。

---

## 5. 30 秒速查 Q&A

### Q1：用 `contains(query.q)` 搜索时，为什么要强加 `autoescape=True`？

`contains` 底层生成 SQL `LIKE '%...%'`；不加 `autoescape=True` 时，用户搜 `%` 或 `_` 会被 PostgreSQL 当成通配符，把不相关的笔记全匹配出来。

### Q2：为什么统计 `total` 要写 `select(func.count()).select_from(base_stmt.subquery())`，而不是直接对 `rows` 取 `len(rows)`？

`len(rows)` 只是当前页截取出来的条数（最多等于 `limit`），前端拿它算不出总页数；对未分页的 `base_stmt` 套子查询再 `COUNT(*)`，才能拿到筛选条件下的真实命中总数。

### Q3：按 `?entry_id=xxx` 筛选时，为什么先查 `BookshelfEntry` 抛 `404`，而不是直接拼进 `WHERE` 返回空列表？

如果直接返回空列表，客户端分不清“这本书还没写笔记”还是“传错了书架 ID / 误传了他人的书架 ID”；先校验归属并统一抛 `404` 语义更清晰，也与书架按 `tag_id` 筛选保持一致。
