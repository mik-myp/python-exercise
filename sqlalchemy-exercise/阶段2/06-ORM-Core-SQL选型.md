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

## 阅读前置与本篇边界

本篇用到前面模块中的这些概念；生疏时先回看[结果形状](../阶段1/04-读路径与结果形状.md)：

- 用 Session 执行实体查询，再用 `scalars()` 取得 `Book` / `ReadingNote`
- 用 `execute()` 执行后，选择行、映射或首列的读取方式
- Session 能跟踪 ORM 实体并参与事务

本篇从例子说明选型，不要求先掌握窗口函数、复杂报表或完整的批量优化。以下片段依赖阶段 2 的 `db.py`、`relationship_models.py` 和已有表；完整运行入口是对应 `unit-2` 脚本。

## 切片0 · 同一查询的三层入口

目标文件：`unit-2/21_orm_core_sql_choice.py`。

同一个“查询所有书”的业务需求，可以用三种入口表达：

| 入口 | 构造语句 | 执行与读取 | 最终元素 |
|---|---|---|---|
| ORM 实体 | `select(Book)` | `session.scalars(...).all()` | 被 Session 管理的 `Book` |
| Core | `select(books_table)` | `connection.execute(...).mappings().all()` | `RowMapping` |
| 原生 SQL | `text("SELECT ...")` | `connection.execute(...).mappings().all()` | `RowMapping` |

三者都查询 `books` 表，选列也相同时可以取得相同数据。**语句、执行入口、读取方法共同决定 Python 结果**；`select(Book)` 自身不会执行，也不能单凭它断言返回完整实体。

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

这里的 `.mappings()` 让每行按列名读取，元素为 `RowMapping`；它没有 ORM 对象状态。去掉 `.mappings()` 则读取普通 `Row`。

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

| 执行与读取 | 最终元素 |
|---|---|
| `session.scalars(select(Book)).all()` | `Book` 实体，Session 跟踪 |
| `session.execute(select(Book.id, Book.title)).mappings().all()` | `RowMapping`，不构成完整实体 |
| `connection.execute(select(books_table.c.id, books_table.c.title)).mappings().all()` | `RowMapping` |
| `connection.execute(text("SELECT id, title FROM books")).mappings().all()` | `RowMapping` |

这里 `.scalars().all()` 只取第一列，因而不能同时取得 `id` 和 `title`。如果改成 `session.execute(select(Book)).mappings()`，映射中的值仍可以是 `Book` 实体；“映射结果”与“是否包含实体”也是不同问题。

## 选型规则

不要用“查询 vs 修改”简单二分。更准确的判断是：

```text
结果是否需要成为被 Session 跟踪的业务对象？
```

| 需求 | 更适合 |
|---|---|
| 查询后修改对象、保存变更、维护关系 | ORM 实体 |
| API 只要部分字段，不修改对象 | ORM 列 / Core / text |
| 按字典批量写入，或一条语句修改一组记录 | Core；ORM 也有批量 DML |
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

关键是 `book` 仍在 Session 中：修改属性会被跟踪，`commit()` 前的 flush 将变化转成 `UPDATE`。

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

下拉框只要两个字段，就明确选择两列，再转成普通字典。这样既不加载完整实体，也不依赖 Session 关闭后访问对象属性。

## 场景示例：Core 批量插入

### 导入大量普通数据

```python
from db import engine
from relationship_models import RelationshipBase
from sqlalchemy import insert


def bulk_insert_notes(book_id: int, contents: list[str]) -> None:
    if not contents:
        return

    notes_table = RelationshipBase.metadata.tables["reading_notes"]

    rows = [
        {"book_id": book_id, "content": content, "rating": None}
        for content in contents
    ]

    with engine.begin() as connection:
        connection.execute(insert(notes_table), rows)
```

每个字典是一条待插入记录，`engine.begin()` 把这一批放在同一事务里。开头先处理空列表，明确表达“没有内容就不插入”。调用方仍需保证 `book_id` 有效、内容符合约束。

这里只说明不创建 ORM 实例的写法；ORM 也支持批量 DML，性能还取决于数据量、驱动和执行方式。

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

一条 `UPDATE` 修改该书的全部笔记，无须先逐个加载对象。条件和值仍由 Core 绑定参数；若同一业务流程里还持有已加载的 ORM 实例，要另行处理它们与数据库值的同步。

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

这里使用的是 PostgreSQL 的 `EXPLAIN` 输出格式，每行是一段计划文本。命令固定，书 ID 单独绑定；同名命令在其他数据库中的格式和选项需要另查。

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
        rows = connection.execute(statement).mappings().all()
        return [dict(row) for row in rows]
```

每行代表“一本书及其笔记数”，不是一条笔记，也没有对应的 ORM 实体。`COUNT(n.id)` 让无笔记的书得到 0；用 `COUNT(*)` 会把外连接保留的那一行也计入。最后显式转成 `dict`，与函数的返回标注一致。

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

## 常见误用

| 误用 | 修正 |
|---|---|
| 为两个字段加载完整 ORM 实体 | 考虑只选列；是否需要实体状态才是选型依据 |
| 以为 Core 不能写表 | Core 支持 DML，只是不管理对象状态 |
| 以为 ORM 不能查询 | ORM 查询很常用，还可只选属性 |
| `text()` 使用 f-string 拼接用户输入 | 固定 SQL + `:param` 绑定参数 |
| 认为 ORM 永远最高级 | 按对象生命周期和语句需求选择 |

## 参考资料

- [SQLAlchemy：选择 ORM 实体、列与 textual SQL](https://docs.sqlalchemy.org/en/21/orm/queryguide/select.html)
- [SQLAlchemy：ORM 批量 DML](https://docs.sqlalchemy.org/en/21/orm/queryguide/dml.html)
