# Memory v2 · 26：`reading_notes` 创建、详情与可选外键归属防守

最近更新：2026-12-03

表建好了，接下来按需长出 `reading_notes` 的前两个接口：`POST /api/v2/notes`（创建笔记）与 `GET /api/v2/notes/{note_id}`（查询单篇详情）。

这一步重点体会两件事：**按资源拆独立路由模块有多清爽**，以及**为什么可选外键必须做业务归属校验**。

---

## 1. 请求与响应模型（[app/schemas.py](../app/schemas.py)）

本步只补当前两个接口需要的两个模型，不提前堆砌更新和分页结构：

```python
class NoteCreate(ForbidBaseModel):
    """校验创建读书笔记请求的标题、正文与可选书架关联。"""

    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    entry_id: str | None = None


class NotePublic(BaseModel):
    """对外公开的读书笔记信息，将 ORM 的 id 映射为 note_id 并过滤 user_id。"""

    model_config = ConfigDict(from_attributes=True)

    note_id: str = Field(validation_alias="id")
    entry_id: str | None
    title: str
    content: str
    created_at: datetime
    updated_at: datetime
```

- `title` 与 `content` 都开启 `strip_whitespace=True` 和 `min_length=1`，直接把 `"   "` 这类纯空白输入拦在 `422` 入口层，与数据库的 `char_length(...) >= 1` 约束前后呼应。
- `entry_id` 默认 `None`，省略或显式传 `null` 都合法，表示不关联书架的独立笔记。
- `NotePublic` 沿用 `TagPublic` 的套路：开启 `from_attributes=True`，把数据库主键 `id` 对外映射成 `note_id`，且刻意不声明 `user_id`。

---

## 2. 新建笔记路由模块（[app/routers/notes.py](../app/routers/notes.py)）

### 为什么 `entry_id` 不能只靠数据库外键兜底？

`reading_notes.entry_id` 虽然有外键指向 `bookshelf_entries.id`，但外键只检查“这条书架记录在表里存不存在”，**完全不管它属于谁**。

如果用户 B 拿到了用户 A 的 `entry_id` 并传进 `POST /api/v2/notes`，数据库外键会直接放行，导致 B 的笔记挂到 A 的书架下。因此只要 `data.entry_id is not None`，服务端必须先查一次“存在且属于当前用户”，查不到统一抛 `404`（不抛 `403`，避免暴露他人 ID 存在性）。

### 为什么不加 `UniqueConstraint("user_id", "entry_id", "title")`？

开发时很容易想到：“要不要限制同一人在同一本书下不能写两篇同名笔记？”如果真加上三列联合唯一约束，会撞上两个很隐蔽的数据库坑：

1. **标准 SQL 里 `NULL != NULL`**：对 `entry_id IS NULL` 的独立笔记，两条 `(u1, NULL, "随感")` 默认根本不会触发唯一冲突（除非额外用 PostgreSQL 15+ 的 `NULLS NOT DISTINCT`）。
2. **与 `ON DELETE SET NULL` 冲突**：如果真强制把 `NULL` 也算相等，用户在《三体》和《沙丘》下各写了一篇《第一章》——以后两本书都从书架删掉时，`ON DELETE SET NULL` 会把两篇笔记的 `entry_id` 都置空，删第二本书时直接撞唯一约束报错，连书架都删不掉。

因此 `reading_notes` 不设业务唯一约束，靠主键 `id` 区分不同笔记即可，创建路由里也就不需要捕 `23505` 冲突分支。

### 路由完整代码（[app/routers/notes.py](../app/routers/notes.py)）

```python
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import BookshelfEntry, ReadingNote, User
from app.schemas import NoQuery, NoteCreate, NotePublic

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
```

---

## 3. 在总装入口挂载路由（[app/main.py](../app/main.py)）

路由拆完后的好处在这一步一目了然——新增一整个业务资源，旧路由文件一行不用改，只需要在 [app/main.py](../app/main.py) 导入并挂载即可：

```python
from app.routers import auth, entries, notes, tags

# ...
app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
app.include_router(notes.router)
```

---

## 4. 关键边界实测清单

在测试库回滚隔离下，本步实测验证了以下 9 项核心场景，并确认原有 `112 passed` 回归测试全绿：

| 验证场景 | 预期结果 |
|---|---|
| 未携带 Bearer Token 请求创建或详情 | `401` |
| 创建不关联书架的独立笔记（含首尾空格） | `201`，自动去首尾空白、`entry_id` 为 `null`、响应不含 `user_id` |
| 创建关联自己书架记录的笔记 | `201`，返回对应 `entry_id` |
| 同用户同书架下创建同名笔记 | `201` 正常允许，不误报冲突 |
| 传入他人的 `entry_id` 或不存在的 `entry_id` | 统一返回 `404`（书架记录不存在） |
| 纯空白标题/正文、未知请求字段、多余查询参数 | `422` |
| `GET /notes/{note_id}` 查自己的笔记 | `200` 返回详情 |
| `GET /notes/{note_id}` 查他人或不存在的笔记 | 统一返回 `404`（笔记不存在） |
| 删除关联的书架记录后再查该笔记详情 | 笔记仍在（`200`），且 `entry_id` 已由数据库 `ON DELETE SET NULL` 自动置为 `null` |
