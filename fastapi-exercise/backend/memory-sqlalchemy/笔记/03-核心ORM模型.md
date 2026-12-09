# Memory v2 · 03：核心 ORM 模型（逐表初版）

最近更新：2026-11-25

数据库连通后，我们按 [v2 设计](../DESIGN.md) 在 [app/models.py](../app/models.py) 里逐张把首期 5 张核心表写出来。

这一步故意先用**最朴素的写法**（暂不加 `NAMING_CONVENTION` 和 `collation="C"`），每写完一张就编译出 PostgreSQL DDL 逐行核对。后面在 Alembic 踩到真实痛点后，我们会在 [第 05 篇](05-约束命名约定与确定性排序规则.md) 完成演进改造。

---

## 1. 五张核心表的关系

一句话概括 5 张表：**用户拥有个人书架记录和私有标签；多用户共享同一份书目；书架记录与标签通过关联表多对多。**

```text
users ──< bookshelf_entries >── books
  │               │
  │               ▼
  └──< tags ──< entry_tags
```

| 模型类 | 数据库表 | 本步核心新概念 |
|---|---|---|
| `User` | `users` | 主键 UUID `default=lambda`、单列 `unique=True`、`CheckConstraint` |
| `Book` | `books` | 跨列复合唯一 `UniqueConstraint` |
| `Tag` | `tags` | 外键 `ForeignKey`、带时区时间 `DateTime(timezone=True)` + `server_default` |
| `BookshelfEntry` | `bookshelf_entries` | 可空列 `Mapped[T \| None]`、`Date` 类型、枚举与跨列 `CHECK` |
| `EntryTag` | `entry_tags` | 复合主键、外键级联删除 `ondelete="CASCADE"` |

> **统一验证方法**：下面每一张表都可以在不碰数据库的情况下，用 `CreateTable(模型.__table__).compile(dialect=postgresql.dialect())` 直接打印 PostgreSQL 建表 SQL 来核对。

---

## 2. `User`（`users` 表）

保存用户账号与密码哈希，并在数据库层兜底拒绝空字符串和重复用户名。

> **演进提示**：下面 5 张表保留的是初版未加 `collation="C"` 与未接入 `NAMING_CONVENTION` 的写法；第 05 篇会统一升级。

```python
from uuid import uuid4

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):
    """用户表：保存账号与密码哈希，用户名唯一。"""

    __tablename__ = "users"

    # 1. 主键用 36 位 UUID 字符串，必须传 lambda 工厂函数（等价于 JS 的 () => crypto.randomUUID()）
    #    如果直接写 default=str(uuid4())，定义类时会立刻算死一个值，后续每个新用户都会撞主键！
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # 2. 用户名长度限制 50，单列唯一（初版故意直接写 unique=True，第 04 篇会看到它生成“无名约束”）
    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    # 3. 密码哈希长度随算法变化（如 Argon2 较长），用不限长的 Text 防止被静默截断
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)

    # 4. 表级 CHECK 约束：NOT NULL 只能拦 None，拦不住空字符串 ""，靠 char_length 按字符数兜底
    __table_args__ = (
        CheckConstraint("char_length(username) >= 1", name="username_not_empty"),
        CheckConstraint(
            "char_length(password_hash) >= 1", name="password_hash_not_empty"
        ),
    )
```

编译出的初版 DDL：

```sql
CREATE TABLE users (
    id VARCHAR(36) NOT NULL,
    username VARCHAR(50) NOT NULL,
    password_hash TEXT NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT username_not_empty CHECK (char_length(username) >= 1),
    CONSTRAINT password_hash_not_empty CHECK (char_length(password_hash) >= 1),
    UNIQUE (username)
)
```

### 2.1 为什么 `default` 必须写 `lambda: str(uuid4())`？

拿 2 条数据模拟一下翻车现场：

- **错误写法 `default=str(uuid4())`**：Python 导入模块定义 `User` 类时就执行了一次 `uuid4()`（假设算出 `"a1b2..."`）。插用户 A 得到 `"a1b2..."`，插用户 B 还是 `"a1b2..."`，直接撞主键报错。
- **正确写法 `default=lambda: str(uuid4())`**：传进去的是一个无参函数，每次执行 `INSERT` 时 SQLAlchemy 才现调一次，确保每条记录拿到全新 UUID。

### 2.2 常见误区：`default` vs `server_default` 的触发时机

刚执行完 `u = User(username="alice", password_hash="hash")` 时，`u.id` 是 **`None`**，不是 UUID。

| 写法 | 谁算出默认值 | 何时触发 | 刚构造 `User(...)` 时 |
|---|---|---|---|
| `default=lambda: str(uuid4())` | Python / SQLAlchemy | `INSERT`（`flush` / `commit`）时 | `None` |
| `server_default=func.now()` | PostgreSQL（写入 DDL） | 数据库执行 `INSERT` 时 | `None` |

### 2.3 `Text` 存哈希与 `char_length` 拦空串

Argon2 等密码哈希长度不固定，用 `Text` 可避免长度超限被截断或报错。

`NOT NULL` 只能挡住 `NULL`，挡不住空字符串 `""`，所以配合 `char_length(...) >= 1`（按字符数统计，中英文一致）在数据库层最后兜底。

> **伏笔提醒**：留意上面 DDL 最后一行的 `UNIQUE (username)`——它**没有约束名**。PostgreSQL 会临场起名 `users_username_key`，第 04 篇生成 Alembic 迁移时就会直接撞见这个坑。

---

## 3. `Book`（`books` 表）

不同作者可以写同名书，同一作者也能写多本书，所以 `title` 和 `author` **都不能**单独 `unique=True`；只有 `(title, author)` 组合完全相同时才算同一本共享书目。

```python
class Book(Base):
    """共享书目表：按 (title, author) 组合唯一，供多个用户书架复用。"""

    __tablename__ = "books"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    author: Mapped[str] = mapped_column(String(100), nullable=False)

    # 1. 跨列唯一不能写在单列 unique=True 上，必须放进 __table_args__ 用 UniqueConstraint
    # 2. PostgreSQL 会自动建联合唯一索引，后面两个用户并发添加同一本新书时，由数据库兜底防重
    __table_args__ = (
        UniqueConstraint("title", "author", name="uq_books_title_author"),
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
        CheckConstraint("char_length(author) >= 1", name="author_not_empty"),
    )
```

编译出的初版 DDL：

```sql
CREATE TABLE books (
    id VARCHAR(36) NOT NULL,
    title VARCHAR(200) NOT NULL,
    author VARCHAR(100) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_books_title_author UNIQUE (title, author),
    CONSTRAINT title_not_empty CHECK (char_length(title) >= 1),
    CONSTRAINT author_not_empty CHECK (char_length(author) >= 1)
)
```

- 跨多列的唯一性必须用 `__table_args__` 中的 `UniqueConstraint("title", "author", ...)`。
- PostgreSQL 会自动为其建立联合唯一索引；以后两用户并发添加同一新书时，由数据库做最终防线。

---

## 4. `Tag`（`tags` 表）

标签归属到具体用户：不同用户可以有同名标签，同一用户下不能重复，并记录带时区的创建时间。

```python
class Tag(Base):
    """个人标签表：归属于单个用户，同一用户下标签名唯一。"""

    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # 1. ForeignKey 里必须写“数据库表名.列名”（"users.id"），不是 Python 类名 "User.id"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    # 2. timezone=True 编译为 PG 的 timestamptz，统一存 UTC 绝对时间点，避开跨机器时区错乱
    #    server_default=func.now() 让数据库统一授时（注意：PG 里 now() 返回当前事务开始时间）
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # 3. (user_id, name) 联合唯一：Alice 和 Bob 可以各自建一个 "科幻"，但 Alice 不能建两个 "科幻"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_tags_user_id_name"),
        CheckConstraint("char_length(name) >= 1", name="name_not_empty"),
    )
```

编译出的初版 DDL：

```sql
CREATE TABLE tags (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_tags_user_id_name UNIQUE (user_id, name),
    CONSTRAINT name_not_empty CHECK (char_length(name) >= 1),
    FOREIGN KEY(user_id) REFERENCES users (id)
)
```

| 写法 | 关键注意点 |
|---|---|
| `ForeignKey("users.id")` | 填**数据库表名.列名**（不是类名 `"User.id"`），类型长度与 `users.id` 对齐 |
| `DateTime(timezone=True)` | 编译为 PG 的 `timestamptz`，统一存 UTC 绝对时间点，避开跨环境时区错乱 |
| `server_default=func.now()` | 写入 DDL `DEFAULT now()`，由数据库统一授时（PG 中为当前事务开始时间） |

---

## 5. `BookshelfEntry`（`bookshelf_entries` 表）

整套模型里业务规则最密集的表：记录某用户书架上某本书的阅读状态、评分与起止日期，一人一书最多一条。

```python
class BookshelfEntry(Base):
    """个人书架记录表：记录用户对某本书的阅读状态、评分与日期。"""

    __tablename__ = "bookshelf_entries"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    book_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("books.id"), nullable=False
    )
    # 1. 状态用 VARCHAR + CHECK 而不是 PG 原生 ENUM，方便以后加减枚举值时平滑迁移
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="want"
    )
    # 2. Mapped[int | None] 等价于 TS 的 number | null，对应数据库 nullable=True
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # 3. 起止阅读日期是纯日历日期 YYYY-MM-DD（无时区概念），用 Date 而不是 DateTime
    started_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    finished_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    # 4. created_at / updated_at 共用 server_default=func.now()，新建时两者严格相等
    #    updated_at 故意不加 onupdate，后续仅在 PATCH 字段真正改变时由业务代码显式刷新
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # 5. 一人一书最多一条 + 三条业务兜底 CHECK（显式写 IS NULL OR ...，让“可留空、填了必须合法”一目了然）
    __table_args__ = (
        UniqueConstraint(
            "user_id", "book_id", name="uq_bookshelf_entries_user_id_book_id"
        ),
        CheckConstraint("status IN ('want', 'reading', 'finished')", name="ck_status"),
        CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_rating"
        ),
        CheckConstraint(
            "started_at IS NULL OR finished_at IS NULL OR started_at <= finished_at",
            name="ck_started_at_finished_at",
        ),
    )
```

编译出的初版 DDL：

```sql
CREATE TABLE bookshelf_entries (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    book_id VARCHAR(36) NOT NULL,
    status VARCHAR(16) DEFAULT 'want' NOT NULL,
    rating INTEGER,
    started_at DATE,
    finished_at DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_bookshelf_entries_user_id_book_id UNIQUE (user_id, book_id),
    CONSTRAINT ck_status CHECK (status IN ('want', 'reading', 'finished')),
    CONSTRAINT ck_rating CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
    CONSTRAINT ck_started_at_finished_at CHECK (started_at IS NULL OR finished_at IS NULL OR started_at <= finished_at),
    FOREIGN KEY(user_id) REFERENCES users (id),
    FOREIGN KEY(book_id) REFERENCES books (id)
)
```

### 5.1 状态为什么用 `String(16)` + `CHECK`，不用 PG 原生 `ENUM`？

PostgreSQL 原生 `ENUM` 后续要重命名或删除枚举值时迁移非常折腾；`VARCHAR + CHECK` 演进成本低得多，也更直观。

### 5.2 `Date` 和 `DateTime(timezone=True)` 怎么选？

`started_at` / `finished_at` 是纯日历日期 `YYYY-MM-DD`（Python `date`），不存在时区换算问题。

而 `created_at` / `updated_at` 是具体时刻，一律用 `DateTime(timezone=True)` 存 UTC 时间点。

### 5.3 `CHECK` 里为什么要显式写 `IS NULL OR ...`？

SQL 的 `CHECK` 只在表达式求值为 `FALSE` 时拒写，遇到 `NULL`（三值逻辑 `UNKNOWN`）默认也会放行。显式写出 `IS NULL OR ...` 是为了让读代码的人一眼明白“允许留空，但填了就必须合法”。

### 5.4 `updated_at` 为什么故意不加 `onupdate`？

两列共用 `server_default=func.now()`，保证同一条 `INSERT` 里 `updated_at == created_at`。后续仅在 PATCH 字段真正变化时由代码显式更新（空 PATCH 或改标签不动它）。

---

## 6. `EntryTag`（`entry_tags` 关联表）

表达书架记录与标签的多对多关系。不需要独立的 `id` 列，也不需要再写 `UniqueConstraint`：

```python
class EntryTag(Base):
    """书架记录与标签的多对多关联表，任一侧删除时级联清理关联。"""

    __tablename__ = "entry_tags"

    # 1. 两列同时标 primary_key=True → 自动合成复合主键 (entry_id, tag_id)，自带非空和联合唯一
    # 2. ondelete="CASCADE"：删书架记录或删标签时，PG 自动清理这里的关联行，不动另一侧主表和共享 books
    entry_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("bookshelf_entries.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    )
```

编译出的初版 DDL：

```sql
CREATE TABLE entry_tags (
    entry_id VARCHAR(36) NOT NULL,
    tag_id VARCHAR(36) NOT NULL,
    PRIMARY KEY (entry_id, tag_id),
    FOREIGN KEY(entry_id) REFERENCES bookshelf_entries (id) ON DELETE CASCADE,
    FOREIGN KEY(tag_id) REFERENCES tags (id) ON DELETE CASCADE
)
```

> **外键的能力边界**：外键只保证 `entry_id` 和 `tag_id` 各自存在，**保证不了它们属于同一个用户**。写关联接口时，服务层必须显式校验两者的 `user_id == current_user.id`。

---

## 7. 30 秒速查 Q&A

### Q1：为什么 `default=str(uuid4())` 是严重 Bug，必须套一层 `lambda`？

不套 `lambda` 会在定义类时就把 `uuid4()` 算死成一个常量字符串，导致所有新插入的行共用同一个主键直接冲突；写成 `lambda: str(uuid4())` 才会每次 `INSERT` 重新生成。

### Q2：刚执行 `u = User(...)` 为什么打印 `u.id` 是 `None`？

`default` 和 `server_default` 都不是在 Python 构造对象时生效，而是在执行 `INSERT`（`flush` 或 `commit`）时才赋值。

### Q3：多对多中间表 `entry_tags` 为什么不用再单独加 `id` 主键和 `UniqueConstraint`？

把 `entry_id` 和 `tag_id` 同时标为 `primary_key=True` 会生成复合主键 `PRIMARY KEY (entry_id, tag_id)`，天生具备“双列非空 + 组合唯一”。

### Q4：有了 `entry_tags` 的双外键，就能防止用户 A 把用户 B 的标签挂到自己书架上吗？

不能。外键只检查目标 ID 存不存在，不管归属人是否一致；必须在业务代码里同时校验记录与标签的 `user_id == current_user.id`。
