# 模块06 · ORM Core SQL 选型

最近更新：2026-11-17

> **本模块问题**
>
> ORM、Core 和原生 SQL 各自适合什么问题？

## 范围

- 对象工作单元 vs SQL 语句中心
- ORM 查询的适用边界
- Core 批量与表达式优势
- `text()` 与驱动 SQL 的使用边界

## 读者已知与不默认已知

进入本模块前，你已经理解：

- ORM 实体查询返回 `Book` / `ReadingNote`
- Core 和 `text()` 查询返回行数据
- `execute()` 返回 `Result`，消费方式决定最终形状
- Session 能跟踪 ORM 实体并参与事务

本模块不默认你理解：

- Core 批量 DML 的完整优势
- CTE / 窗口函数 / 复杂报表
- SQL 注入细节
- ORM、Core 与 SQL 在企业架构中的固定比例

## 切片0 · 同一查询的三层入口

目标文件：`unit-2/21_orm_core_sql_choice.py`。

同一个“查询所有书”的业务需求，可以用三种入口表达：

| 入口 | 写法 | 最终对象 | Session 是否跟踪 |
|---|---|---|---|
| ORM 实体 | `select(Book)` | `Book` | 是 |
| Core | `select(books_table)` | `RowMapping` | 否 |
| 原生 SQL | `text("SELECT ...")` | `RowMapping` | 否 |

三者发出的 SQL 都查询 `books` 表，业务结果一致；差异在于 Python 侧拿到什么对象，以及后续能否参与 ORM 工作区。

### ORM 实体

```python
books = session.scalars(select(Book).order_by(Book.id)).all()
```

返回 `Book` 实体。适合继续修改属性、维护关系状态，最后由 Session flush / commit。

### Core

```python
books_table = RelationshipBase.metadata.tables["books"]
rows = connection.execute(
    select(books_table).order_by(books_table.c.id)
).mappings().all()
```

返回 `RowMapping`。它不会被 Session 跟踪，适合语句导向的查询、批量操作和报表。

### 原生 SQL

```python
rows = connection.execute(
    text("SELECT id, title FROM books ORDER BY id")
).mappings().all()
```

同样返回 `RowMapping`。适合已有 SQL、数据库特有语法或临时诊断。

## 切片1 · 只查部分列

目标文件：`unit-2/22_partial_columns.py`。

API 只需要 `id` 和 `title` 时，不一定要加载完整 ORM 实体：

```python
session.execute(
    select(Book.id, Book.title).order_by(Book.id)
).mappings().all()
```

虽然写的是 ORM 模型属性，但结果不是 `Book` 实体，而是 `RowMapping`。

| 写法 | 结果 |
|---|---|
| `select(Book)` | `Book` 实体，Session 跟踪 |
| `select(Book.id, Book.title)` | `RowMapping`，不构成完整实体 |
| `select(books.c.id, books.c.title)` | `RowMapping` |
| `text("SELECT id, title ...")` | `RowMapping` |

`.mappings().all()` 适合多列结果；`.scalars().all()` 只取一列，不适合同时读取 `id` 和 `title`。

## 选型规则

不要用“查询 vs 修改”简单二分。更准确的判断是：

```text
结果是否需要成为被 Session 跟踪的业务对象？
```

| 需求 | 更适合 |
|---|---|
| 查询后修改对象、保存变更、维护关系 | ORM 实体 |
| API 只要部分字段，不修改对象 | ORM 列 / Core / text |
| 批量插入、更新、删除 | Core 常见 |
| 复杂报表、聚合、CTE | Core / text |
| 数据库特有语法或已有优化 SQL | text |

ORM 也能查询，Core/SQL 也能写入；区别在于对象生命周期和语句控制方式。

## `text()` 的安全边界

危险写法：

```python
text(f"SELECT id FROM books WHERE title = '{title}'")
```

用户输入被拼进 SQL 文本，可能改变 SQL 原意，造成 SQL 注入。

安全写法：

```python
statement = text("SELECT id FROM books WHERE title = :title")
connection.execute(statement, {"title": title})
```

`:title` 是占位符，参数单独传递，数据库把输入当作值而不是 SQL 代码。

ORM / Core 的：

```python
where(Book.title == title)
```

会自动生成绑定参数，不需要手写 `:title`。

## 场景示例：ORM 实体

### 查询后修改业务对象

```python
from db import SessionLocal
from relationship_models import Book
from sqlalchemy import select


def rename_book(book_id: int, new_title: str) -> None:
    with SessionLocal() as session:
        book = session.scalar(
            select(Book).where(Book.id == book_id)
        )

        if book is None:
            raise ValueError("图书不存在")

        book.title = new_title
        session.commit()
```

适合原因：

- 返回 `Book` 实体。
- 对象被 Session 跟踪。
- 修改属性后，commit 前自动 flush UPDATE。
- 不需要手写 `UPDATE books SET title = ...`。

## 场景示例：ORM 列

### API 只需要部分字段

```python
from db import SessionLocal
from relationship_models import Book
from sqlalchemy import select


def list_book_options() -> list[dict[str, object]]:
    with SessionLocal() as session:
        rows = session.execute(
            select(Book.id, Book.title).order_by(Book.id)
        ).mappings().all()

        return [
            {"id": row["id"], "title": row["title"]}
            for row in rows
        ]
```

适合原因：

- 不构造完整 `Book` 实体。
- SQL 明确只查询 `id` / `title`。
- 结果只是只读 API 数据。
- 不需要修改对象或导航关系。

典型用途：下拉框、搜索预览、导出字段、列表页部分列。

## 场景示例：Core 批量插入

### 导入大量普通数据

```python
from db import engine
from relationship_models import RelationshipBase
from sqlalchemy import insert


def bulk_insert_notes(book_id: int, contents: list[str]) -> None:
    notes_table = RelationshipBase.metadata.tables["reading_notes"]

    rows = [
        {"book_id": book_id, "content": content, "rating": None}
        for content in contents
    ]

    with engine.begin() as connection:
        connection.execute(insert(notes_table), rows)
```

适合原因：

- 数据来自字典列表，不需要先创建 ORM 对象。
- 语句导向，适合批量写入。
    - `engine.begin()` 提供事务边界，成功自动提交。
    - 适合导入、迁移、批量初始化。

注意：这个例子只说明 Core 写入方式；不代表所有场景都比 ORM 快，真实性能要看数据量、驱动和批量执行方式。

## 场景示例：Core 批量更新

### 按条件修改一组记录

```python
from db import engine
from relationship_models import RelationshipBase
from sqlalchemy import update


def clear_ratings(book_id: int) -> None:
    notes_table = RelationshipBase.metadata.tables["reading_notes"]

    with engine.begin() as connection:
        connection.execute(
            update(notes_table)
            .where(notes_table.c.book_id == book_id)
            .values(rating=None)
        )
```

适合原因：

- 修改范围明确：某本书的全部笔记。
- 不需要逐个加载 ORM 对象。
- 条件和值直接体现在一条 UPDATE 语句中。
- 参数自动绑定，避免 SQL 注入。

## 场景示例：`text()` 数据库诊断

### 执行 PostgreSQL 特有命令

```python
from db import engine
from sqlalchemy import text


def explain_book_query(book_id: int) -> list[str]:
    statement = text(
        """
        EXPLAIN
        SELECT id, title
        FROM books
        WHERE id = :book_id
        """
    )

    with engine.connect() as connection:
        return connection.execute(
            statement,
            {"book_id": book_id},
        ).scalars().all()
```

适合原因：

- `EXPLAIN` 是 PostgreSQL 命令，不是通用 SQLAlchemy 表达式。
- SQL 文本固定，参数用 `:book_id` 绑定。
- 适合诊断、数据库能力和临时工具脚本。

## 场景示例：`text()` 报表查询

### 已有固定统计 SQL

```python
from db import engine
from sqlalchemy import text


def count_notes_by_book() -> list[dict[str, object]]:
    statement = text(
        """
        SELECT b.id, b.title, COUNT(n.id) AS note_count
        FROM books b
        LEFT JOIN reading_notes n ON n.book_id = b.id
        GROUP BY b.id, b.title
        ORDER BY b.id
        """
    )

    with engine.connect() as connection:
        return connection.execute(statement).mappings().all()
```

适合原因：

- SQL 结构清晰，可直接审查。
- 聚合结果没有对应 ORM 实体。
- 结果是行数据，不需要 Session 状态。
- 适合报表和统计查询。

## 场景示例：`text()` 返回 ORM 实体

### 已有 SQL 但仍需对象工作区

```python
from relationship_models import Book
from sqlalchemy import select, text
from sqlalchemy.orm import Session


def load_book_by_sql(session: Session, book_id: int) -> Book | None:
    statement = select(Book).from_statement(
        text(
            """
            SELECT id, title
            FROM books
            WHERE id = :book_id
            """
        )
    )

    return session.scalar(statement, {"book_id": book_id})
```

直接执行 `text()` 会得到行数据，因为 SQL 字符串本身不指定 ORM 类。此处把调用方已有的 Session 传入；返回对象仍在该 Session 内，可以修改或访问关系，调用方决定提交与关闭。`select(Book).from_statement(...)` 告诉 SQLAlchemy：这条 textual SELECT 的结果按 `Book` 映射，并通过 Session 构造成实体。

使用条件：

- SQL 是固定且可信的。
- 参数仍用 `:param` 绑定。
- SELECT 的列能满足 `Book` 映射需要。
- 后续确实需要对象状态。

## 场景速查

| 场景 | 推荐 |
|---|---|
| 查询后修改对象、维护关系状态 | ORM 实体 |
| API 只返回部分字段 | ORM 列 / Core / text |
| 批量插入 | Core 常见 |
| 批量更新/删除 | Core 常见 |
| PostgreSQL 诊断命令 | text |
| 已有固定报表 SQL | text |
| 已有 SQL 但结果要 ORM 管理 | `select(Book).from_statement(text(...))` |

## 常见误用

| 误用 | 修正 |
|---|---|
| 为两个字段加载完整 ORM 实体 | 考 ORM 列 / Core / text |
| 以为 Core 不能写表 | Core 支持 DML，只是不管理对象状态 |
| 以为 ORM 不能查询 | ORM 查询很常用，还可只选属性 |
| `text()` 使用 f-string 拼接用户输入 | 固定 SQL + `:param` 绑定参数 |
| 认为 ORM 永远最高级 | 按对象生命周期和语句需求选择 |
