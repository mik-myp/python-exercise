# 模块06 · ORM Core SQL 选型

最近更新：2026-11-20

> **本模块问题**
>
> ORM、Core 和原生 SQL 各自适合什么问题？

## 阅读前置与本篇边界

本篇承接[结果形状](../阶段1/04-读路径与结果形状.md)：Session 可以跟踪实体，也可以只执行列查询；`execute()` 之后还要选择行、映射或首列的读取方式。选型时，要把这些能力与调用方接下来要做的事配对。

本篇通过同一数据的查询与写入例子说明选型，不要求先掌握窗口函数、复杂报表或完整批量优化。片段依赖阶段 2 的 `db.py`、`relationship_models.py` 和已创建的表；完整执行入口是对应 `unit-2` 脚本。

先用三个问题定位选择：

| 判断问题 | 影响 |
|---|---|
| 返回值要不要成为被 Session 跟踪的业务对象？ | 决定是否需要 ORM 实体 |
| 只需要哪些列，还是需要对象关系和生命周期？ | 决定完整实体或部分列 |
| 查询是否依赖数据库特有语法或已有 SQL？ | 决定是否使用 `text()` 或方言能力 |

下面先用三种入口查询同一张表，再改变后续使用需求。请比较返回值和对象状态，不要把 ORM、Core、SQL 记成各自固定的返回类型。

## 切片0 · 同一查询的三层入口

目标文件：`unit-2/21_orm_core_sql_choice.py`。

同一个“查询所有书”的业务需求，可以用三种入口表达：

| 入口 | 构造语句 | 执行与读取 | 最终元素 |
|---|---|---|---|
| ORM 实体 | `select(Book)` | `session.scalars(...).all()` | 被 Session 管理的 `Book` |
| Core | `select(books_table)` | `connection.execute(...).mappings().all()` | `RowMapping` |
| 原生 SQL | `text("SELECT ...")` | `connection.execute(...).mappings().all()` | `RowMapping` |

三者都查 `books`，本例输出的业务字段可以相同；区别是 Python 中拿到受 Session 管理的对象，还是按列读取的行。先看下面每个例子的表达式、执行对象和读取方法，不要仅凭“用了模型类”判断结果。

### ORM 实体

```python
books = session.scalars(select(Book).order_by(Book.id)).all()
```

`select(Book)` 只构造查询；Session 执行后，`scalars()` 从结果中取得 `Book` 实体。若下一步要改标题或维护关系，可以继续在该 Session 中操作，最后 flush / commit。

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

与前例相比，这里仍用 Session，却把 `select(Book)` 改成两列，并用 `.mappings()` 读取。因此每项是包含 `id`、`title` 的 `RowMapping`，没有完整 `Book` 的对象状态。

| 执行与读取 | 最终元素 |
|---|---|
| `session.scalars(select(Book)).all()` | `Book` 实体，Session 跟踪 |
| `session.execute(select(Book.id, Book.title)).mappings().all()` | `RowMapping`，不构成完整实体 |
| `connection.execute(select(books_table.c.id, books_table.c.title)).mappings().all()` | `RowMapping` |
| `connection.execute(text("SELECT id, title FROM books")).mappings().all()` | `RowMapping` |

若对 `select(Book.id, Book.title)` 使用 `.scalars().all()`，只会取第一列 ID，标题不会一起保留。反过来，对 `select(Book)` 使用 `.mappings()`，映射里的值仍可以是实体。读取方式决定怎样访问一行，行里装什么还要回到 SELECT 内容判断。

## 选型规则

先确定后续用途，再选表达方式。下面是适用方向，不是互斥限制，也不表示某种 API 必然更快：

| 需求 | 更适合 |
|---|---|
| 查询后修改对象、保存变更、维护关系 | ORM 实体 |
| API 只要部分字段，不修改对象 | ORM 列 / Core / text |
| 按字典批量写入，或一条语句修改一组记录 | Core；ORM 也有批量 DML |
| 复杂报表、聚合、CTE | Core / text |
| 数据库特有语法或已有优化 SQL | text |

例如，“查到书后改标题”和“下拉框只展示书名”虽然都是查询，前者需要实体跟踪，后者只需固定字段。下面先比较这两种用途，再看批量写入、诊断与已有 SQL 的复用。

## `text()` 的安全边界

若直接把用户输入拼进 SQL 文本：

```python
text(f"SELECT id FROM books WHERE title = '{title}'")
```

输入就可能改变语句结构，造成 SQL 注入。固定结构并单独传值：

```python
statement = text("SELECT id FROM books WHERE title = :title")
connection.execute(statement, {"title": title})
```

`:title` 是绑定参数占位符，实际值另行交给 `execute()`，输入中的引号于是仍属于数据。这处理的是“值如何进入 SQL”，不代表输入已经符合业务范围或调用者已经有权访问该记录。

ORM / Core 的表达式：

```python
statement = select(Book).where(Book.title == title)
```

其中 `.where(...)` 是语句的方法，比较值会成为绑定参数，不需要手写 `:title`。这里沿用已导入的 `select`、模型 `Book` 和待查询的 `title`，只构造语句，还没有执行。动态表名、列名不是普通值参数，不能用 `:table` 代替；若 SQL 结构需要变化，应从受控白名单选择标识符。

## 场景示例：ORM 实体

需求是按 ID 找到书并改名。这里保留完整实体，是为了让当前 Session 跟踪这次属性变化：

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

需求改成下拉框选项，只返回 ID 和标题，不继续修改对象：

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

若输入本来就是某本书的一组笔记内容，可以直接整理成参数字典，无须先逐个构造 ORM 实体：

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

每个字典是一条待插入记录；同一个 `execute()` 接收字典列表，SQLAlchemy 以批量参数方式执行，`engine.begin()` 则把这批写入放入同一事务。空列表提前返回，避免发出没有业务数据的写入。调用方仍需保证 `book_id` 有效、内容满足约束。

这里只展示不创建 ORM 实例的 Core 写法；ORM 也有批量 DML。速度不能只由 API 名称推断，还取决于数据量、驱动和事务批次；两种方式在 Session 中已加载对象的同步行为也不同。

## 场景示例：Core 批量更新

若要清空某本书所有笔记的评分，可让一条 UPDATE 按条件处理整组记录：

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

一条 `UPDATE` 修改该书的全部笔记，无须先逐个加载对象。条件和值由 Core 表达式绑定；若同一流程还持有已加载的 ORM 实例，这次 Engine 直连写入不会自动把这些对象的内存属性同步成新值，应避免混用或明确刷新对象。

## 场景示例：`text()` 数据库诊断

前面模块的 EXPLAIN 已有固定命令文本，结果又是计划行，直接用 `text()` 执行并读取首列：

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

已有固定统计 SQL 时，可以保留原语句并明确每行的业务含义。本例每本书返回一行笔记计数，包括没有笔记的书：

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

若已有 SQL，但后续仍要在 Session 中修改对象，就需要把结果与 ORM 映射接起来：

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

与前面的 `connection.execute(text(...))` 不同，这里用 `select(Book).from_statement(...)` 指定将 textual SELECT 的结果映射为 `Book`，再通过调用方传入的 Session 执行。返回实体仍由该 Session 管理，后续修改、关系访问、提交与关闭也由调用方安排。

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
