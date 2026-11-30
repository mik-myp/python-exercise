# Memory v2 · 14：书架部分更新、`MISSING` 哨兵与 `updated_at` 边界

最近更新：2026-11-26

详情与删除跑通后，这一步专攻书架单条记录最考验细节的接口：**`PATCH /api/v2/entries/{entry_id}`**。

这个接口集中了 REST 部分更新中最容易踩坑的三个设计点：

1. **三态字段区分**：如何区分“省略字段（不动）”和“显式传 `null`（清空）”？
2. **跨数据库原值的完整日期校验**：单看 PATCH 请求体合法，但和数据库原值一合并就不合法怎么办？
3. **`updated_at` 精准维护**：空 `{}` 或传入相同值时不能乱改更新时间。

---

## 1. 用 `MISSING` 实现三态 `EntryUpdate`（[app/schemas.py](../app/schemas.py)）

对照 [DESIGN.md](../DESIGN.md#entryupdate)，`PATCH /entries/{entry_id}` 只允许 4 个字段（传 `title`、`author`、`book_id`、`user_id`、`tags` 均属于未知字段，直接 `422`）：

| 字段 | 省略键 | 显式传 `null` | 合法值 |
|---|---|---|---|
| `status` | 保留原值 | **拒绝 `422`** | `"want"` / `"reading"` / `"finished"` |
| `rating` | 保留原值 | **清空为 `None`** | 严格 JSON 整数 `1～5` |
| `started_at` | 保留原值 | **清空为 `None`** | 有效 ISO 日期 `YYYY-MM-DD` |
| `finished_at` | 保留原值 | **清空为 `None`** | 有效 ISO 日期 `YYYY-MM-DD` |

如果用 `= None` 当默认值，`{}`（不改评分）和 `{"rating": null}`（清空评分）解析出来都是 `None`，肉眼和代码都分不开。

引入 Pydantic 的 `MISSING` 哨兵后，三态一目了然：

```python
from pydantic import MISSING


class EntryUpdate(ForbidBaseModel):
    """校验部分更新书架记录的请求体，用 MISSING 区分省略与显式 null。"""

    status: ReadingStatus | MISSING = MISSING

    rating: Annotated[int, Field(strict=True, ge=1, le=5)] | None | MISSING = MISSING

    started_at: date | None | MISSING = MISSING

    finished_at: date | None | MISSING = MISSING
```

- `status` 没写 `| None`：省略时为 `MISSING`，显式传 `{"status": null}` 直接被 Pydantic 拒绝返回 `422`；
- `rating`、`started_at`、`finished_at` 同时包含 `| None | MISSING`：
  - 省略字段 → `data.model_dump(exclude_unset=True)` 里**没有这个键**；
  - 显式 `null` → `data.model_dump(exclude_unset=True)` 里**有这个键且值为 `None`**。

---

## 2. 合并原值后的完整日期校验（与 422 数组契约）

为什么日期顺序不能只在 `EntryUpdate` 里用 `@model_validator` 校验？

看一个真实场景：数据库里原记录 `finished_at = 2026-11-15`，客户端只发 `{"started_at": "2026-11-16"}`。单看请求体只有 `started_at` 一个字段，无法看出错误；**合并数据库原值后**，`2026-11-16 > 2026-11-15` 才暴露出日期倒挂！

因此必须在路由中拿数据库原值合并出“完整候选日期”后再校验：

```python
updates = data.model_dump(exclude_unset=True)

# dict.get() 在键存在且值为 None（显式清空）时会返回 None；仅键不存在时回退原值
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
```

> **契约细节**：按 [API.md](../API.md#4-错误响应) 与 [DESIGN.md](../DESIGN.md#详情更新和删除)，所有 `422` 校验错误的 `detail` 必须保持**数组形状**（含 `loc`、`msg`、`type`），跨字段日期冲突把 `loc` 标为 `["body"]`，不要返回纯字符串。

---

## 3. 精准维护 `updated_at`：只在真正变化时才更新并提交

### 踩坑记录：JS 下标赋值 + 无条件刷新 `updated_at`

```python
# ❌ 初版踩到的两个坑：
# 1. Python 的 ORM/Pydantic 实例不支持 obj[field] 下标访问，真正修改字段时会直接炸 TypeError！
# 2. 不判断是否有真实变更，空 PATCH {} 也会发 UPDATE 改掉 updated_at！
for field in updates:
    if getattr(book_shelf_entry, field) != updates[field]:
        book_shelf_entry[field] = data[field]

book_shelf_entry.updated_at = datetime.now(UTC)
db.commit()
```

### ✅ 正确写法：`setattr()` + `changed` 标记

按契约约定：`{}` 空 PATCH 或传入与原记录完全相同的值，**不改变 `updated_at`**，也不发多余的 `UPDATE` SQL：

```python
changed = False
for field, value in updates.items():
    if getattr(book_shelf_entry, field) != value:
        setattr(book_shelf_entry, field, value)
        changed = True

if changed:
    book_shelf_entry.updated_at = datetime.now(UTC)
    db.commit()
```

> **前端转 Python 必记**：JS 里 `obj[key] = val` 可以改对象属性，但在 Python 里中括号 `[]` 只给 `dict`/`list` 用；动态读写类实例属性必须用 `getattr(obj, key)` 和 `setattr(obj, key, val)`。

---

## 4. `PATCH /api/v2/entries/{entry_id}` 完整实现（[app/main.py](../app/main.py)）

```python
from datetime import UTC, datetime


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
    """部分更新当前用户的指定书架记录，仅在字段真正变化时刷新 updated_at。"""
    # 1. 联表查出当前用户的记录与对应共享书目，不存在或非本人返回 404
    row = db.execute(
        select(BookshelfEntry, Book)
        .join(Book, BookshelfEntry.book_id == Book.id)
        .where(
            BookshelfEntry.id == entry_id,
            BookshelfEntry.user_id == current_user.id,
        )
    ).one_or_none()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    (book_shelf_entry, book) = row

    # 2. 提取显式提交的字段，合并数据库原值后校验完整日期顺序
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

    # 3. 逐字段比对，仅在值真正变化时写回并刷新 updated_at
    changed = False
    for field, value in updates.items():
        if getattr(book_shelf_entry, field) != value:
            setattr(book_shelf_entry, field, value)
            changed = True

    if changed:
        book_shelf_entry.updated_at = datetime.now(UTC)
        db.commit()

    # 4. 联表查出该记录关联的标签（带纵深防御），组装完整响应返回
    tags_result = db.scalars(
        select(Tag)
        .join(EntryTag, EntryTag.tag_id == Tag.id)
        .where(
            EntryTag.entry_id == book_shelf_entry.id,
            Tag.user_id == current_user.id,
        )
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
```

---

## 5. 验证清单

1. **空 PATCH `{}` 与相同值 PATCH**：均返回 `200`，且 **`updated_at` 保持原值不变**，终端日志无 `UPDATE`。
2. **省略 vs 显式 `null`**：仅传 `{"status": "reading"}` 保留原有 `rating` 和日期且 `updated_at` 变新；传 `{"rating": null, "finished_at": null}` 成功清空对应字段。
3. **跨原值日期冲突**：原 `finished_at` 为 `2026-11-15`，单传 `{"started_at": "2026-11-16"}` → `422`（`detail` 为数组且 `loc: ["body"]`），原记录与 `updated_at` 不变；同一次 PATCH 同时传 `{"started_at": "2026-11-16", "finished_at": null}` → `200` 成功。
4. **非法字段与类型**：`{"status": null}`、`{"rating": "4"}`、`{"rating": true}`、`{"title": "新书名"}`、`?foo=1` → 全部 `422`。
5. **跨用户与不存在**：用户 B `PATCH` 用户 A 的记录或传 `not-a-uuid` → `404` `{"detail": "书架记录不存在"}`。
