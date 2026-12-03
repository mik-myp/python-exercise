# Memory v2 · 27：`reading_notes` 列表分页、筛选与字面搜索

最近更新：2026-12-03

这一步为长篇读书笔记补上列表接口 `GET /api/v2/notes`，把**单表动态筛选、`subquery` 统计总数、`contains(..., autoescape=True)` 字面搜索、确定性排序与分页**一次独立写全。

---

## 1. 列表查询与响应模型（[app/schemas.py](../app/schemas.py)）

与书架列表保持一致的分页与排序契约：

```python
NoteSort = Literal["created_at_desc", "created_at_asc"]


class NoteListPublic(BaseModel):
    """读书笔记列表的分页响应结构。"""

    items: list[NotePublic]
    total: int
    offset: int
    limit: int


class NoteListQuery(ForbidBaseModel):
    """校验读书笔记列表的分页、书架筛选、搜索与排序参数。"""

    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=100)] = 20
    q: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
        ]
        | None
    ) = None
    entry_id: str | None = None
    sort: NoteSort = "created_at_desc"
```

- `NoteListQuery` 继承 `ForbidBaseModel`，传入未声明的查询参数（如 `?unknown=1`）或纯空白 `?q=%20%20` 会在入口直接返回 `422`。

---

## 2. 列表路由实现（[app/routers/notes.py](../app/routers/notes.py)）

因为只查单张表 `ReadingNote`（不需要连 `Book` 表，也没有多对多标签的 N+1 问题），整段查询非常清爽：

```python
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
```

---

## 3. 两个容易忽略的细节

### 1. ORM 列表转 Pydantic 的两种等价写法

`NotePublic` 开启了 `from_attributes=True`，并且 `note_id` 配了 `validation_alias="id"`，所以手动传 `id=item.id` 或直接调用 `model_validate` 都能工作：

```python
# 显式逐字段构造（直观，依赖 validation_alias="id" 接住 id）
items = [NotePublic(id=item.id, entry_id=item.entry_id, ...) for item in rows]

# 更精简的写法：直接从 ORM 属性批量校验转换
items = [NotePublic.model_validate(item) for item in rows]
```

### 2. 为什么不能省略 `id.asc()` 次排序键

如果同一秒内连续创建多篇笔记，仅按 `created_at DESC` 排序时，PostgreSQL 对时间相同的行不保证稳定顺序，翻页（`offset=0, limit=2` → `offset=2, limit=2`）可能出现重复或漏条。加上 `ReadingNote.id.asc()` 后，任意时刻的排序结果都完全确定。

---

## 4. 关键边界实测清单

| 验证场景 | 预期结果 |
|---|---|
| 未携带 Token 请求列表 | `401` |
| 空笔记列表 | `200`，`items=[]`、`total=0` |
| 默认排序（`created_at_desc`）+ 同时间戳次排序 `id ASC` + 跨用户隔离 | 仅返回当前用户笔记，同时间两篇严格按 `id` 升序 |
| `sort=created_at_asc` 与 `offset=1&limit=2` 分页 | `total` 保持过滤后总数 `4`，`items` 精确截取 2 条 |
| 按自己的 `entry_id` 筛选 | 仅返回挂在该书架记录下的笔记 |
| 按他人或不存在的 `entry_id` 筛选 | 统一返回 `404` |
| 搜索 `q=100%`、`q=%`、`q=_`、正文关键词以及 `entry_id + q` 组合 | 精确字面命中，不把 `%` / `_` 当通配符乱匹配 |
| 非法 `offset / limit / sort / 空白 q / 未知查询参数` | `422` |
