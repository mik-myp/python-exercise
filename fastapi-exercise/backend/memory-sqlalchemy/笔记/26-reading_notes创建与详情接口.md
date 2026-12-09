# Memory v2 · 26：`reading_notes` 创建、详情与可选外键归属防守

最近更新：2026-12-09

表建好了，接下来按需长出 `reading_notes` 的前两个接口：`POST /api/v2/notes`（创建笔记）与 `GET /api/v2/notes/{note_id}`（查询单篇详情）。

这一步重点体会两件事：**按资源拆独立路由模块有多清爽**，以及**为什么可选外键必须做业务归属校验**。

---

## 1. 请求与响应模型（[app/schemas.py](../app/schemas.py)）

本步只补当前两个接口需要的两个模型，不提前堆砌更新和分页结构：

```python
class NoteCreate(ForbidBaseModel):
    """校验创建读书笔记请求的标题、正文与可选书架关联。"""

    # 1. 继承 ForbidBaseModel（extra="forbid"）：多传 user_id 或拼错字段名直接 422 拒收
    # 2. strip_whitespace=True + min_length=1：把 "   " 纯空白输入拦在入口层，与数据库 CHECK 约束前后呼应
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    # 3. entry_id 默认 None：省略或显式传 null 都合法，表示不关联任何书架记录的独立笔记
    entry_id: str | None = None


class NotePublic(BaseModel):
    """对外公开的读书笔记信息，将 ORM 的 id 映射为 note_id 并过滤 user_id。"""

    # from_attributes=True：允许 FastAPI 直接把 ORM 实例（note.id / note.title）序列化成 JSON
    model_config = ConfigDict(from_attributes=True)

    # validation_alias="id"：内部读 ORM 的 note.id，对外响应字段名叫 note_id；且刻意不声明 user_id 自动过滤掉
    note_id: str = Field(validation_alias="id")
    entry_id: str | None
    title: str
    content: str
    created_at: datetime
    updated_at: datetime
```

---

## 2. 新建笔记路由模块（[app/routers/notes.py](../app/routers/notes.py)）

### 为什么 `entry_id` 不能只靠数据库外键兜底？

`reading_notes.entry_id` 虽然有外键指向 `bookshelf_entries.id`，但外键只检查“这条书架记录在表里存不存在”，**完全不管它属于谁**。

拿两个用户推演一次越权场景就明白了：

```text
数据库里有：用户 A 的书架记录 e_A
用户 B 发起：POST /api/v2/notes {"title": "偷挂", "content": "...", "entry_id": "e_A"}

  ├── 如果只靠数据库外键 ──▶ e_A 确实存在 ──▶ 数据库直接放行！（B 的笔记挂到了 A 的书架下）
  └── 加上业务归属查询   ──▶ WHERE id = 'e_A' AND user_id = 'user_B' 查不到 ──▶ 统一返回 404
```

这里统一抛 `404` 而不是 `403`——如果给存在的他人 ID 返 `403`、给不存在的 ID 返 `404`，攻击者就能靠状态码差异探测出别人真实的书架 ID。

### 为什么不加 `UniqueConstraint("user_id", "entry_id", "title")`？

开发时很容易想到：“要不要限制同一人在同一本书下不能写两篇同名笔记？”如果真加上三列联合唯一约束，会撞上两个很隐蔽的数据库坑：

#### 坑 1：标准 SQL 里 `NULL != NULL`

对 `entry_id IS NULL` 的独立笔记，两条 `(u1, NULL, "随感")` 在标准 SQL 眼里不算相等，默认根本不会触发唯一冲突（除非额外用 PostgreSQL 15+ 的 `NULLS NOT DISTINCT`）。

#### 坑 2：与 `ON DELETE SET NULL` 冲突

假如真强制把 `NULL` 也算相等，用户在《三体》和《沙丘》下各写了一篇《第一章》——以后两本书都从书架删掉时，`ON DELETE SET NULL` 会把两篇笔记的 `entry_id` 都置空，删第二本书时直接撞唯一约束报错，连书架都删不掉。

因此 `reading_notes` 不设业务唯一约束，靠主键 `id` 区分不同笔记即可，创建路由里也就不需要捕 `23505` 冲突分支。

### 路由完整代码（[app/routers/notes.py](../app/routers/notes.py)）

> **演进提示**：本步先新建 `app/routers/notes.py` 并实现创建与详情两个路由；列表、局部更新与删除接口会在后续步骤直接增量追加到这个文件里。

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
    # 1. 若传入了 entry_id，先同时按 id 和 current_user.id 校验书架记录归属：
    #    数据库外键只校验“存在性”，不校验“属于谁”，不查就会允许用户 B 把笔记挂到用户 A 的书架上
    if data.entry_id is not None:
        existing_book_shelf_entry = db.scalar(
            select(BookshelfEntry).where(
                BookshelfEntry.id == data.entry_id,
                BookshelfEntry.user_id == current_user.id,
            )
        )
        if not existing_book_shelf_entry:
            # 统一返 404（不返 403），防止探测他人书架 ID 是否存在
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书架记录不存在",
            )

    # 2. user_id 一律取自登录态 current_user.id（绝不信任客户端传参），写入数据库并提交
    note = ReadingNote(
        user_id=current_user.id,
        entry_id=data.entry_id,
        title=data.title,
        content=data.content,
    )

    db.add(note)
    db.commit()

    # 3. 直接返回 ORM 实例，由 response_model=NotePublic 自动映射 note_id 并过滤 user_id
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
    # 1. 同时按 note_id 和 current_user.id 查询：找不到或属于他人统一抛 404，避免暴露他人笔记存在性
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

# ...（CORS、422 脱敏处理器与健康检查保持不变）
app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
app.include_router(notes.router)
```

---

## 4. 30 秒速查 Q&A

### Q1：数据库已经有 `entry_id -> bookshelf_entries.id` 外键了，为什么创建笔记时还要自己查一次 `bookshelf_entries`？

数据库外键只保证“目标行存在”，不管它属于哪个用户；业务层必须带 `user_id == current_user.id` 再查一次，才能挡住跨用户越权挂载。

### Q2：查不到或无权访问他人资源时，为什么统一返回 `404` 而不是 `403`？

返回 `403` 等于间接告诉对方“这个 UUID 确实存在，只是你不配看”；统一返回 `404` 可以避免暴露他人资源 ID 的存在性。

### Q3：`create_note` 路由里为什么不需要先手动调 `db.refresh(note)` 再返回？

在默认 `expire_on_commit=True` 下，FastAPI 序列化 `NotePublic` 访问 `note.created_at` 等服务端默认字段时，SQLAlchemy 会在同一 Session 尚未关闭前自动懒加载回填；而 `db.commit()` 后直接返回 `note` 就能正确拿到数据库生成的全部字段。
