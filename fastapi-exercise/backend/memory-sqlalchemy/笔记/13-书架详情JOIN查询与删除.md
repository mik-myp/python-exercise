# Memory v2 · 13：书架记录详情（`JOIN` 查询）与删除

最近更新：2026-11-30

添加书架记录跑通后，这一步实现单条记录的读取与删除：

- `GET /api/v2/entries/{entry_id}`：按归属查询单条书架记录（含共享书目与已关联标签）
- `DELETE /api/v2/entries/{entry_id}`：删除个人书架记录（级联清关联，不删书目和标签）

---

## 1. 详情查询：`JOIN` 一次查出记录与书目 + 纵深防御查关联标签

单条书架记录的响应 `EntryPublic` 需要来自 **3 张表**的数据：
1. `bookshelf_entries`（个人状态、评分、日期、时间戳）
2. `books`（共享书目 `book_id`、`title`、`author`）
3. `tags`（通过 `entry_tags` 关联的标签列表，按 `(Tag.created_at.asc(), Tag.id.asc())` 升序）

### 先弄清：`select(BookshelfEntry, Book).join(...)` 到底返回什么？

`bookshelf_entries` 里只存了 `book_id`，书名和作者在 `books` 表。`JOIN` 的作用就是按 `book_id = books.id` 把两张表的行**拼成一行**：

```text
bookshelf_entries 的行                   books 的行
(id=E1, book_id=B1, status=reading)  +  (id=B1, title=Python 入门, author=某某)
        └──────────── 拼成一行 ────────────┘
```

SQLAlchemy 在 `select(...)` 里写了两个类，每一行就会带回**两个 ORM 对象**，装在一个类似元组的 `Row` 里：

```python
row = db.execute(
    select(BookshelfEntry, Book)
    .join(Book, BookshelfEntry.book_id == Book.id)
    .where(BookshelfEntry.id == entry_id)
).one_or_none()

# row 形如 (<BookshelfEntry E1>, <Book B1>)，所以才能这样拆
(book_shelf_entry, book) = row
```

对应的 SQL 只有一条（日志里会逐列写出字段，这里用 `.*` 省略）：

```sql
SELECT bookshelf_entries.*, books.*
FROM bookshelf_entries JOIN books ON bookshelf_entries.book_id = books.id
WHERE bookshelf_entries.id = :entry_id
```

`.one_or_none()` 的意思是：查到 1 行返回这一行，查不到返回 `None`，查到多行直接报错。下面的坑就出在“查不到时返回 `None`”上。

### ① 踩坑记录：`.one_or_none()` 不能直接元组解包

```python
# ❌ 踩坑写法：查不到记录时返回 None，对 None 元组解包直接炸 500 TypeError！
(book_shelf_entry, book) = db.execute(...).one_or_none()
if not book_shelf_entry:  # 根本走不到这一行
    raise HTTPException(status_code=404, detail="书架记录不存在")

# ✅ 正确写法：先用单变量接住判空，再解包
row = db.execute(...).one_or_none()
if not row:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="书架记录不存在",
    )
(book_shelf_entry, book) = row
```

### ② 纵深防御：查关联标签为什么也要加上 `Tag.user_id == current_user.id`？

正常业务流程下，写关联接口时会同时校验记录和标签都属于当前用户。但 `entry_tags` 的数据库外键只保证 `entry_id` 和 `tag_id` 各自存在，**外键本身拦不住“A 的记录误挂了 B 的标签”**。

在读路径上多加一个条件 `Tag.user_id == current_user.id` 几乎零性能开销，却多一道保险：就算以后有脚本或人工修数据在 `entry_tags` 里混进了跨用户脏关联，读接口也绝不会泄露别人的私密标签（实测验证已通过）。

### ③ 详情路由实现（[app/main.py](../app/main.py)）

```python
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
```

> **踩坑备忘**：`db.scalars(...)` 返回的是结果迭代器 `ScalarResult`，必须调用 `.all()` 取出 `list[Tag]`，再通过 `TagPublic.model_validate(tag)` 逐个转成公开模型（因为 `EntryPublic` 上未开启 `from_attributes=True`）。

---

## 2. 删除书架记录：`DELETE /api/v2/entries/{entry_id}`

### 踩坑记录：漏加 `user_id` 条件等于开放越权删除（IDOR）

```python
# ❌ 严重越权漏洞：只按 entry_id 查，用户 B 拿到 A 的 ID 就能直接删掉 A 的记录！
existing_book_shelf_entry = db.scalar(
    select(BookshelfEntry).where(BookshelfEntry.id == entry_id)
)

# ✅ 必须同时限定当前用户归属，不属于本人一律返回 404
existing_book_shelf_entry = db.scalar(
    select(BookshelfEntry).where(
        BookshelfEntry.id == entry_id,
        BookshelfEntry.user_id == current_user.id,
    )
)
```

### 删除路由实现（[app/main.py](../app/main.py)）

```python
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
```

---

## 3. 验证清单

1. **查询本人详情 + 纵深防御**：`GET /api/v2/entries/{entry_id}` → `200`，返回完整 `EntryPublic`；即使 `entry_tags` 中人为混入其他用户的标签，也只返回当前用户自己的标签。
2. **跨用户与非法 ID 隔离**：用户 B 查或删用户 A 的 `entry_id`，或传 `not-a-uuid` → 全部 `404` `{"detail": "书架记录不存在"}`。
3. **多余查询参数**：`GET` / `DELETE` 带 `?foo=1` → `422`。
4. **删除与边界验证**：用户 A 删除自己的记录 → `204` 空响应体；再查或再删 → `404`；`entry_tags` 关联行已由 `CASCADE` 自动清空，同时共享书目 `books`、用户 A 的 `tags` 与用户 B 对同一本书的记录均保持完好。
