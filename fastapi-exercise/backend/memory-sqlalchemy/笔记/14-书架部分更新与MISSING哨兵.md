# Memory v2 · 14：书架部分更新、`MISSING` 哨兵与 `updated_at` 边界

最近更新：2026-11-30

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
    """校验书架局部更新请求体，用 MISSING 区分未传与显式传 null。"""

    # 为什么不用默认 None？因为 PATCH 必须区分三种意图（类比 TS 里的 undefined vs null vs 具体值）：
    # 1. 没传该字段 -> 保持 MISSING（model_dump(exclude_unset=True) 不包含它，保留数据库原值）
    # 2. 显式传 null -> 值为 None（清空该可空字段）
    # 3. 传具体值 -> 更新为新值
    # 注意 status 没有 | None，因此省略可保原值，显式传 {"status": null} 会被 Pydantic 直接 422 拒收
    status: ReadingStatus | MISSING = MISSING

    rating: Annotated[int, Field(strict=True, ge=1, le=5)] | None | MISSING = MISSING

    started_at: date | None | MISSING = MISSING

    finished_at: date | None | MISSING = MISSING
```

拿 `rating` 字段看三种输入经过 `data.model_dump(exclude_unset=True)` 后的区别：

- **省略字段** `{}` → `updates` 为 `{}`（不包含 `"rating"` 键，不动原值）。
- **显式清空** `{"rating": null}` → `updates` 为 `{"rating": None}`（键存在且值为 `None`，清空数据库字段）。
- **更新为新值** `{"rating": 5}` → `updates` 为 `{"rating": 5}`。

---

## 2. 合并原值后的完整日期校验（与 422 数组契约）

为什么日期顺序不能只在 `EntryUpdate` 里用 `@model_validator` 校验？

看一个真实场景：数据库里原记录 `finished_at = 2026-11-15`，客户端只发 `{"started_at": "2026-11-16"}`。单看请求体只有 `started_at` 一个字段，无法看出错误；**合并数据库原值后**，`2026-11-16 > 2026-11-15` 才暴露出日期倒挂！

因此必须在路由中拿数据库原值合并出“完整候选日期”后再校验：

```python
# 1. 仅提取客户端本次显式传入的字段
updates = data.model_dump(exclude_unset=True)

# 2. 用 dict.get(key, 原值) 合并候选日期（绝对不能用 updates.get("started_at") or 原值！）：
#    - 省略 started_at（键不在 updates 里）-> 返回原值 book_shelf_entry.started_at
#    - 显式传 {"started_at": null}（键在 updates 里且值为 None）-> 返回 None，代表要清空它
#    - 传新日期 {"started_at": "2026-11-16"} -> 返回新日期对象
new_started_at = updates.get("started_at", book_shelf_entry.started_at)
new_finished_at = updates.get("finished_at", book_shelf_entry.finished_at)

# 3. 合并后两日期均非空且开始晚于结束时，返回与 Pydantic 一致的数组形 422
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

> **演进提示**：下面保留的是路由写在 `app/main.py` 时的形态；第 23 篇会将书架路由整体拆分到 [app/routers/entries.py](../app/routers/entries.py)。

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
    """局部更新当前用户的书架记录，仅在字段真实变更时刷新 updated_at。"""
    # 1. 连表查询书架记录与书目并锁定当前用户归属，不存在或属于他人一律 404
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

    # 2. 局部更新核心（MISSING 哨兵 + exclude_unset=True）：
    #    - 仅提取本次显式传入的字段，与数据库原值合并出完整候选日期后再校验顺序
    #    - 防止只传 started_at 时晚于库里已有的 finished_at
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

    # 3. 逐项比对新旧值（动态读写 ORM 属性必须用 getattr/setattr，不能像 JS 那样写 obj[field]）
    #    只有至少 1 个字段真实发生变化时才刷新 updated_at 并提交（空 {} 或同值 PATCH 不刷时间、不发 UPDATE）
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
```

---

## 5. 30 秒速查 Q&A

### Q1：PATCH 模型里为什么不能把可选字段默认值写成 `= None`，非要用 `MISSING`？

如果默认值是 `None`，前端发 `{}`（不想动评分）和发 `{"rating": null}`（明确清空评分）解析完都是 `None`，完全无法区分；引入 `MISSING` 哨兵再配合 `model_dump(exclude_unset=True)`，省略和显式清空才泾渭分明。

### Q2：为什么 `new_started_at = updates.get("started_at", old)` 不能改写成 `updates.get("started_at") or old`？

当客户端显式传 `{"started_at": null}` 想清空开始日期时，`updates["started_at"]` 的值是 `None`；写成 `or old` 会把 `None` 当成假值悄悄回退成旧日期，导致字段永远清不掉！

### Q3：为什么在 Python 里给 ORM 对象动态赋值不能写 `entry[field] = value`？

JS 里 `obj[key]` 可以读写对象属性，但 Python 中括号 `[]` 只用于字典/列表等支持下标协议的容器；动态读写类实例属性必须用内置函数 `getattr(obj, key)` 和 `setattr(obj, key, val)`。

### Q4：为什么发送空 `{}` 或与原值完全相同的 PATCH 时，不能更新 `updated_at`？

`updated_at` 语义上代表“记录最后一次发生真实变更的时间”。加一个 `changed` 标记只在值真的变了才刷新时间并 `db.commit()`，既遵守语义又省掉一次无效 `UPDATE`。
