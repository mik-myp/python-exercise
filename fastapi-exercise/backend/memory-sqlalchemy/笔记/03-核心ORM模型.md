# Memory v2 · 03：核心 ORM 模型（逐表初版）

最近更新：2026-11-25

数据库连通后，我们按 [v2 设计](../DESIGN.md) 在 [app/models.py](../app/models.py) 里逐张把首期 5 张核心表写出来。

这一步故意先用**最朴素的写法**（暂不加 `NAMING_CONVENTION` 和 `collation="C"`），每写完一张就编译出 PostgreSQL DDL 逐行核对。后面在 Alembic 踩到真实痛点后，我们会在 [第 05 篇](05-约束命名约定与确定性排序规则.md) 完成演进改造。

---

## 全局关系速览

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

## 1. `User`（`users` 表）

保存用户账号与密码哈希，并在数据库层兜底拒绝空字符串和重复用户名。

```python
from uuid import uuid4

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):
    """用户表：保存账号与密码哈希，用户名唯一。"""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)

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

### 为什么 `default` 必须写 `lambda: str(uuid4())`？

如果写成 `default=str(uuid4())`，Python 在**定义类时**就立刻执行了一次 `uuid4()`，所有新用户都会拿到同一个固定 UUID。传 `lambda` 函数进去，SQLAlchemy 才会每次插入时重新生成。

### 常见误区：`default` vs `server_default` 的触发时机

刚执行完 `u = User(username="alice", password_hash="hash")` 时，`u.id` 是 **`None`**，不是 UUID。

| 写法 | 谁算出默认值 | 何时触发 | 刚构造 `User(...)` 时 |
|---|---|---|---|
| `default=lambda: str(uuid4())` | Python / SQLAlchemy | `INSERT`（`flush` / `commit`）时 | `None` |
| `server_default=func.now()` | PostgreSQL（写入 DDL） | 数据库执行 `INSERT` 时 | `None` |

### 另两个细节

- **`Text` + `char_length(...) >= 1`**：Argon2 等密码哈希长度不固定，用 `Text` 防止截断；`NOT NULL` 管不住空串 `""`，靠 `char_length`（按字符数算）兜底。
- **留个伏笔**：留意上面 DDL 最后一行的 `UNIQUE (username)`——它**没有约束名**。PostgreSQL 会临场起名 `users_username_key`，第 04 篇生成 Alembic 迁移时我们会直接撞见这个坑。

---

## 2. `Book`（`books` 表）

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

## 3. `Tag`（`tags` 表）

标签归属到具体用户：不同用户可以有同名标签，同一用户下不能重复，并记录带时区的创建时间。

```python
class Tag(Base):
    """个人标签表：归属于单个用户，同一用户下标签名唯一。"""

    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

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

## 4. `BookshelfEntry`（`bookshelf_entries` 表）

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
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="want"
    )
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    finished_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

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

### 四个设计取舍

- **状态用 `String(16)` + `CHECK`，不用 PG 原生 `ENUM`**：原生 `ENUM` 后续改值迁移很折腾，`VARCHAR + CHECK` 演进成本低得多。
- **`Date` vs `DateTime(timezone=True)`**：`started_at` / `finished_at` 是纯日历日期 `YYYY-MM-DD`（Python `date`），不涉及时区；时间点一律用 `DateTime(timezone=True)`。
- **显式写出 `IS NULL OR ...`**：SQL 的 `CHECK` 只在求值为 `FALSE` 时拒写，遇到 `NULL`（`UNKNOWN`）也会放行；显式写出来让“允许留空、填了必须合法”一目了然。
- **`updated_at` 故意不加 `onupdate`**：两列共用 `server_default=func.now()`，保证同一条 `INSERT` 里 `updated_at == created_at`；后续仅在 PATCH 字段真正变化时由代码显式更新（空 PATCH 或改标签不动它）。

---

## 5. `EntryTag`（`entry_tags` 关联表）

表达书架记录与标签的多对多关系。不需要独立的 `id` 列，也不需要再写 `UniqueConstraint`：

```python
class EntryTag(Base):
    """书架记录与标签的多对多关联表，任一侧删除时级联清理关联。"""

    __tablename__ = "entry_tags"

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

- **复合主键**：两列同时标 `primary_key=True`，自动合并为 `PRIMARY KEY (entry_id, tag_id)`，自带非空且联合唯一。
- **级联删除 `ondelete="CASCADE"`**：删书架记录或删标签时，PostgreSQL 自动清理关联行，不动另一侧实体和共享书目 `books`。

> **外键的能力边界**：外键只保证 `entry_id` 和 `tag_id` 各自存在，**保证不了它们属于同一个用户**。写关联接口时，服务层必须显式校验两者的 `user_id == current_user.id`。

---

至此 5 张表的初版 ORM 写完，但数据库里目前还是空的。接下来在 [第 04 篇](04-Alembic原理与首版迁移.md) 用 Alembic 把表落库，并直面初版模型暴露出来的无名约束问题。
