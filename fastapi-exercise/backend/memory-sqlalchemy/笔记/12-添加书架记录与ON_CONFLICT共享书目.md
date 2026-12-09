# Memory v2 · 12：添加书架记录与 `ON CONFLICT` 共享书目

最近更新：2026-11-30

个人标签 CRUD 已经闭环，这一步进入核心业务：**`POST /api/v2/entries`**。

这条接口把多表协作中最典型的三个硬核点一次串起来：

- **Pydantic 严格类型与跨字段校验**：`rating` 拒绝字符串/布尔/小数，双日期非空时拒绝开始晚于结束；
- **从“单表思路”到“多表组装响应”**：`BookshelfEntry` 表里只有 `book_id`，没有 `.book` 和 `.tags` 属性，必须显式组装 `EntryPublic`；
- **从“先查再插”演进到 `ON CONFLICT DO NOTHING`**：双会话并发创建同一本新书时，彻底避免 `uq_books_title_author` 撞库炸事务。

---

## 1. 请求与响应模型（[app/schemas.py](../app/schemas.py)）

### ① 为什么 `rating` 必须加 `strict=True`？

Pydantic v2 默认会做宽松类型转换：不加 `strict=True` 时，`"4"`、`true`（Python 中 `bool` 是 `int` 子类！）和 `4.0` 都会被静默转成整数放行。加上 `strict=True` 后，只认真正的 JSON 整数 `1～5` 或 `null`。

### ② 跨字段日期顺序校验：`@model_validator(mode="after")`

单字段约束拿不到另一个字段的值。用 `@model_validator(mode="after")` 在所有字段解析完毕后统一校验：两个日期都非空且 `started_at > finished_at` 时抛 `ValueError`，FastAPI 自动返回脱敏 `422`（`loc` 为 `["body"]`）。

### ③ 本步新增模型

```python
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ReadingStatus = Literal["want", "reading", "finished"]


class EntryCreate(ForbidBaseModel):
    """校验添加书架记录的请求体，包含严格整数评分与日期顺序校验。"""

    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    author: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    status: ReadingStatus = "want"

    # 1. strict=True：拒绝字符串 "4"、小数 4.0、布尔 true（Python 里 bool 是 int 子类！），只认纯整数 1～5 或 null
    rating: Annotated[int | None, Field(strict=True, ge=1, le=5, default=None)]

    started_at: date | None = None

    finished_at: date | None = None

    # 2. 跨字段校验必须用 model_validator(mode="after")：等所有字段解析成 date 对象后再比较大小
    @model_validator(mode="after")
    def validate_date_order(self):
        """确保开始阅读日期不晚于完成阅读日期。"""
        if (
            self.started_at is not None
            and self.finished_at is not None
            and self.started_at > self.finished_at
        ):
            raise ValueError("开始日期不能晚于结束日期")
        return self


class BookPublic(BaseModel):
    """对外公开的书目信息，将 ORM 的 id 映射为 book_id。"""

    # 需要通过 BookPublic.model_validate(book) 从 ORM 实例按属性读取，并把 id 映射成 book_id
    model_config = ConfigDict(from_attributes=True)

    book_id: str = Field(validation_alias="id")

    title: str

    author: str


class EntryPublic(BaseModel):
    """对外公开的单条书架记录（含嵌套书目与标签列表）。"""

    # 注意：EntryPublic 由路由手动传关键字参数组装（EntryPublic(entry_id=..., book=...)）
    # 所以这里绝不能给 entry_id 加 validation_alias="id"，否则手动传 entry_id=... 会报 id Field required！
    entry_id: str

    book: BookPublic

    status: ReadingStatus

    rating: int | None

    started_at: date | None

    finished_at: date | None

    tags: list[TagPublic]

    created_at: datetime

    updated_at: datetime
```

> **踩坑备忘**：`EntryPublic` 是手动组装多表数据构造的（`EntryPublic(entry_id=..., book=...)`），因此 `entry_id` **不要**加 `validation_alias="id"`，否则手动传 `entry_id=...` 时会报 `id Field required`；只有需要直接 `BookPublic.model_validate(book)` 从 ORM 取值的 `BookPublic` 才保留 `from_attributes=True` 和 `validation_alias="id"`。

---

## 2. 先踩坑再演进：从直白初版到 `ON CONFLICT DO NOTHING`

### ① 第一版踩坑：直接 `return book_shelf_entry` + 无条件插入 `Book`

```python
# ❌ 初版踩到的两个坑：
# 1. 无条件建书：只要书目已存在，db.flush() 直接撞 uq_books_title_author 炸 500
book = Book(title=data.title, author=data.author)
db.add(book)
db.flush()
...
# 2. 直接返回 ORM 对象：BookshelfEntry 只有 book_id，没有 .book 和 .tags，炸 ResponseValidationError
return book_shelf_entry
```

### ② 第二版（简单思维）：先 `SELECT` 再 `INSERT` + 显式组装 `EntryPublic`

补齐显式组装 `EntryPublic(...)`，并改成先查书目、不存在再插入：

```python
# ⚠️ 单线程全通，但存在并发竞态窗口：
book = db.scalar(
    select(Book).where(Book.title == data.title, Book.author == data.author)
)

if not book:
    book = Book(title=data.title, author=data.author)
    db.add(book)
    db.flush()
```

单线程的 6 组常规场景全部通过。但用两个独立数据库连接模拟用户 A 和用户 B **同时添加一本全新书目**时，立刻复现翻车现场：

```text
Step 1 双方 SELECT 结果: None None
Step 2 用户 A 建书成功: f62b6b20-ac3a-49c0-af41-f440cf672882
Step 3 用户 B 在 db.flush() 直接炸裂: IntegrityError sqlstate= 23505
报错详情: duplicate key value violates unique constraint "uq_books_title_author"
```

用户 B 明明是第一次添加这本书，却因为在 `db.flush()` 撞上书目唯一约束直接收到 `500`；就算放进下面的 `try ... except`，也会把 `23505` 误判成 `409 "该书已在书架中"`。

### ③ 终版演进：PostgreSQL `INSERT ... ON CONFLICT DO NOTHING`

使用 PostgreSQL 方言提供的 `pg_insert`，把“不存在就插，已存在就静默跳过”压缩成一条原子 SQL，**不触发异常、不打断当前事务**，代码反而比 `if not book:` 更短：

> **演进提示**：下面保留的是路由写在 `app/main.py` 时的形态；第 23 篇会将书架路由整体拆分到 [app/routers/entries.py](../app/routers/entries.py)。

```python
from sqlalchemy.dialects.postgresql import insert as pg_insert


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
    # 1. 并发安全复用共享书目表 books（按 (title, author) 唯一）：
    #    不能用“先 SELECT 再 INSERT”，否则两个用户同时加同一本新书时第二个会撞唯一约束炸事务
    #    用 PostgreSQL 的 ON CONFLICT DO NOTHING 原子尝试插入（已存在就静默跳过），紧接着再 SELECT 稳稳拿到 book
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

    # 3. 拼装新创建的书架详情返回（新建记录尚未关联标签，tags 为空列表）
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
```

- `Book.id` 上定义的 `default=lambda: str(uuid4())` 在 `pg_insert(Book)` 执行时会自动触发；
- `pg_insert(Book)` 和 `db.add(book_shelf_entry)` 在**同一个事务**里，最后由 `db.commit()` 一起提交，任一步失败都会整体回滚。

---

## 3. 深入理解并发竞态（Race Condition）

### ① 放慢 1000 倍：双事务在 PostgreSQL 里的真实时间轴

“先查再插”之所以在并发下会炸，是因为存在 **TOCTOU（Time-of-Check to Time-of-Use）间隙**：检查与写入之间隔着网络往返和调度，两个独立连接会交错执行：

```text
时间   用户 A（事务 T1）                           用户 B（事务 T2）
──────────────────────────────────────────────────────────────────────────────
t1    BEGIN;
      SELECT * FROM books WHERE ... -> None
t2                                                 BEGIN;
                                                   SELECT * FROM books WHERE ... -> None
                                                   (Read Committed 下看不到未提交的 T1)
t3    INSERT INTO books (...)                      (T1 先占住唯一索引键，尚未 COMMIT)
t4                                                 INSERT INTO books (...)
                                                   ⏸️ PG 发现唯一索引冲突，T2 原地挂起等待 T1
t5    COMMIT;  ✅ A 成功落盘
t6                                                 💥 T2 被唤醒：发现 T1 提交了！
                                                      → 抛 23505，整条事务 T2 进入 aborted！
```

而换成 `INSERT ... ON CONFLICT DO NOTHING` 后：

- t4 时 T2 同样短暂等待 T1 结束；
- t5 T1 提交后，T2 醒来看到冲突，因 `DO NOTHING` **静默跳过（影响 0 行），既不抛异常也不弄废事务**；
- t6 T2 执行下一句 `SELECT` 时，因为 PostgreSQL 默认的 **Read Committed 隔离级别每条语句都会刷新最新快照**，T2 立刻就能查到 T1 刚提交的那条 `Book`，稳稳拿到同一个 `book.id`。

### ② 绑定单个用户的资源也会有并发竞态吗？

会。哪怕资源完全归属单用户（`tags`、`bookshelf_entries`），同一个用户手抖双击、弱网自动重试、或多端同时操作，依然会同时发出两个请求。

真正决定写法不同的，不是“有没有并发”，而是**撞车后业务上希望谁赢**：

| 撞车对象 | 谁在撞车 | 业务预期 | 对应解法 |
|---|---|---|---|
| **共享书目 `books`** | 用户 A 和用户 B | **两个人都必须成功 `201`**，共用同一 `book_id` | **`ON CONFLICT DO NOTHING` + 再 `SELECT`** |
| **个人资源 `users` / `tags` / `bookshelf_entries`** | 同用户连点两次 / 抢同名账号 | **只允许 1 个成功 `201`**，另一个必须拒绝 `409` | **`UNIQUE` 约束 + 捕 `23505` 回滚转 `409`** |

### ③ 后端最常见的 3 类并发竞态与数据库根治武器

| 竞态类型 | 典型场景 | 数据库级解法 |
|---|---|---|
| **并发重复创建** | 同时建同一共享书目、重复注册、重复建标签 | `UNIQUE` + `ON CONFLICT DO NOTHING`，或捕 `23505` 转 `409` |
| **并发覆盖 / 超卖** | 两个请求同时扣同一账户余额、抢最后 1 件库存 | 条件更新，再验 `rowcount == 1` |
| **并发重复执行** | 两人同时点“批准执行”（Stage 4 Agent 审批会用到） | 状态抢占，再验 `rowcount == 1` |

后两类的 SQL 长这样，核心是把“判断”和“修改”合进同一条语句里，由数据库一次性原子完成：

```sql
-- 扣款：余额不够时 WHERE 不命中，影响 0 行
UPDATE accounts SET balance = balance - 80 WHERE id = :id AND balance >= 80;

-- 抢占：只有 status 还是 pending 的那个请求能改成功
UPDATE approvals SET status = 'executing' WHERE id = :id AND status = 'pending';
```

> **心法**：Python 层的 `if` 永远挡不住跨请求并发；凡涉及唯一性、扣减或状态流转，必须把最终裁决权下沉到数据库原子机制。

---

## 4. 30 秒速查 Q&A

### Q1：同样是唯一约束冲突，为什么共享书目 `books` 用 `ON CONFLICT DO NOTHING`，而 `bookshelf_entries` 用 `except IntegrityError` 转 `409`？

取决于业务预期：两人同时添加同一本新书，**两个人都应该成功 `201`** 并共用同一 `book_id`，所以冲突要静默跳过；同用户重复收藏同一本书，**只允许第 1 次成功**，第 2 次必须拒绝返 `409`。

### Q2：`rating` 字段为什么必须加 `strict=True`？

Pydantic v2 默认会做宽松类型转换，且 Python 中 `bool` 是 `int` 的子类；不加 `strict=True` 时，`"4"`、`true`、`4.0` 都会被静默转成整数放行。

### Q3：为什么 `EntryPublic.entry_id` 不能像 `BookPublic.book_id` 那样写 `validation_alias="id"`？

`BookPublic` 是直接喂 ORM 对象（`BookPublic.model_validate(book)`）去读 `book.id` 的；而 `EntryPublic` 是路由里手动传 `EntryPublic(entry_id=...)` 组装的，一旦加了 `validation_alias="id"`，传 `entry_id=` 会直接报 `id Field required`。

### Q4：`pg_insert(Book)...on_conflict_do_nothing()` 跳过插入后，紧接着同一事务里 `SELECT` 真的能查到别人刚提交的书吗？

能。PostgreSQL 默认事务隔离级别是 **Read Committed**，同一事务内每条新语句都会重新获取最新已提交快照，因此紧接着的 `SELECT` 一定能稳稳查到并发事务刚提交的 `Book`。
