# Memory v2 · 28：`reading_notes` 局部更新、删除与回归验收

最近更新：2026-12-09

这一步补齐 `reading_notes` 最后两个接口：`PATCH /api/v2/notes/{note_id}`（局部更新与三态改绑/解绑）与 `DELETE /api/v2/notes/{note_id}`（删除笔记但不影响书架记录），并把对应的权限、空更新与级联边界纳入自动化回归测试。

---

## 1. 局部更新模型 `NoteUpdate` 与三态推演（[app/schemas.py](../app/schemas.py)）

复用了 `EntryUpdate` 的 `MISSING` 哨兵模式，把“客户端没传这个字段”与“客户端显式传了 `null`”彻底区分开（类似 JS 里区分属性压根不存在的 `undefined` 与显式传入的 `null`）：

```python
class NoteUpdate(ForbidBaseModel):
    """校验读书笔记局部更新请求体：title/content 不可清空，entry_id 支持三态（省略/传 null 解绑/传新 ID 改绑）。"""

    # 1. title 与 content 不允许传 null（类型里不带 None），但可以省略（默认 MISSING）
    title: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
        ]
        | MISSING
    ) = MISSING
    content: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | MISSING
    ) = MISSING
    # 2. entry_id 同时包含 None 和 MISSING，构成三态：
    #    - 省略 -> MISSING（保持原关联不变）
    #    - 传 null -> None（解绑书架，变成独立笔记）
    #    - 传字符串 -> 改绑到新的书架记录（路由层再校验归属）
    entry_id: str | None | MISSING = MISSING
```

拿一条现有笔记做一次极小推演，5 种请求的行为边界一目了然：

```text
数据库当前行：title="旧标题", content="旧正文", entry_id="e1", updated_at=T1

  请求 1：PATCH {"title": null}      ──▶ NoteUpdate 入口直接 422（title 不含 None）
  请求 2：PATCH {}                   ──▶ updates = {} ──▶ changed=False ──▶ updated_at 保持 T1
  请求 3：PATCH {"title": "旧标题"}  ──▶ updates = {"title": "旧标题"} ──▶ 新旧值相同 ──▶ changed=False ──▶ updated_at 保持 T1
  请求 4：PATCH {"entry_id": null}   ──▶ updates = {"entry_id": None} ──▶ 不查书架表，直接解绑置空 ──▶ updated_at 刷为 T2
  请求 5：PATCH {"entry_id": "e2"}   ──▶ updates = {"entry_id": "e2"} ──▶ 先查 e2 归属当前用户 ──▶ 改绑并刷 updated_at
```

---

## 2. 局部更新与删除路由（[app/routers/notes.py](../app/routers/notes.py)）

增量追加到 [app/routers/notes.py](../app/routers/notes.py)：

```python
# ...（前序 create_note、get_note、get_notes 省略）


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
    # 1. 同时校验 note_id 与 user_id，防止越权修改他人笔记或暴露他人笔记存在性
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

    # 2. 用 exclude_unset=True 只取出客户端显式传了的字段（配合 MISSING 哨兵区分三态）：
    #    - 没传 entry_id：updates 里没有 "entry_id"，保持原关联不动
    #    - 传 {"entry_id": null}：updates["entry_id"] 为 None，解除与书架记录的关联（不需要查书架表）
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

    # 3. 逐项比对新旧值，只有至少 1 个字段真实变更时才刷新 updated_at 并提交
    #    （空 PATCH {} 或传了和数据库一模一样的同值 PATCH，都不误刷 updated_at，也不做多余 commit）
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

    # 2. 删除笔记并提交（仅删除笔记本身，不会伤及关联的书架记录和共享书目）
    db.delete(existing_note)
    db.commit()
```

> **为什么 `if "entry_id" in updates and updates["entry_id"] is not None:` 两半条件缺一不可？**
> 只写 `updates.get("entry_id") is not None` 也能达到相同效果；把两半显式拆开更直观——只有客户端明确传了非空的 `entry_id`（打算改绑）时才去查 `bookshelf_entries`，传 `null`（解绑）或压根没传时都不做多余查询。

---

## 3. 30 秒速查 Q&A

### Q1：为什么 `PATCH` 更新模型里不能把默认缺省值直接设为 `None`？

如果默认是 `None`，客户端“没传 `entry_id`（不想动）”和“显式传 `{"entry_id": null}`（想解绑书架）”在模型字段上看起来都是 `None`；必须用 `MISSING` 哨兵配合 `model_dump(exclude_unset=True)` 才能严格区分。

### Q2：为什么空 `PATCH {}` 或同值 `PATCH` 不应该刷新 `updated_at`？

`updated_at` 表示记录内容最后一次真实发生变更的时间；客户端重复提交相同内容时如果无脑刷时间，会导致前端按更新时间排序乱跳、缓存失效，也多了一次无意义的数据库写入。

### Q3：删笔记与删书架记录的双向影响分别是什么？

删笔记（`DELETE /api/v2/notes/{note_id}`）只删笔记行本身，关联的书架记录与书目毫发无损；反过来删书架记录时，靠外键 `ON DELETE SET NULL`，笔记依然保留，只是它的 `entry_id` 自动变成 `NULL`。
