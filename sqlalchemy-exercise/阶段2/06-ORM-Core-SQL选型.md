# 模块 06：ORM、Core 与原生 SQL 选型

最近更新：2026-11-23

SQLAlchemy 同时提供 ORM、Core 和原生 `text()` 三层入口，它们不是“高级替代低级”的关系，而是面向不同后续用途的工具。选型前先回答三个问题：**需不需要 Session 跟踪变更？只要哪几列？是否依赖数据库特有或已有 SQL？**

> 前置基础：[读路径与结果形状](../阶段1/04-读路径与结果形状.md) · [事务边界与失败恢复](03-事务边界与失败恢复.md)

---

## 1. 同一个查询的三层入口对比

查询全部图书时，三种入口拿到的业务字段一样，区别在于**返回元素是否受 Session 生命周期管理**：

| 入口 | 语句构造 | 执行与读取 | 返回元素 |
|---|---|---|---|
| **ORM 实体** | `select(Book)` | `session.scalars(...).all()` | 受 Session 管理的 `Book` 对象 |
| **Core** | `select(books_table)` | `connection.execute(...).mappings().all()` | `RowMapping`（按列名读取，无 ORM 状态） |
| **原生 SQL** | `text("SELECT ...")` | `connection.execute(...).mappings().all()` | `RowMapping` |

```python
# 1. ORM 实体：适合后续修改属性、维护关系并提交
books = session.scalars(select(Book).order_by(Book.id)).all()

# 2. Core：通过 Table 元数据构造，无对象状态开销
books_table = RelationshipBase.metadata.tables["books"]
core_rows = connection.execute(
    select(books_table).order_by(books_table.c.id)
).mappings().all()  # 去掉 .mappings() 则返回普通 Row

# 3. 原生 SQL：适合已有优化 SQL、方言语法或临时诊断
raw_rows = connection.execute(
    text("SELECT id, title FROM books ORDER BY id")
).mappings().all()
```

---

## 2. 只查部分列与结果形状边界

如果接口或下拉框只需要 `id` 和 `title`，不必加载完整实体，可以直接在 `Session` 里只选部分列：

```python
rows = session.execute(
    select(Book.id, Book.title).order_by(Book.id)
).mappings().all()  # 每项是含 id / title 的 RowMapping，不是 Book 实体
```

结果形状永远由 **SELECT 内容 + 读取方法** 共同决定，而不是“用了 Session 就一定返回 ORM 对象”：

| 写法 | 返回元素 | 注意点 |
|---|---|---|
| `session.scalars(select(Book)).all()` | `Book` 实体 | Session 跟踪修改 |
| `session.execute(select(Book.id, Book.title)).mappings().all()` | `RowMapping` | 无实体状态，Session 关闭后仍安全可读 |
| `session.scalars(select(Book.id, Book.title)).all()` | 仅 `id` 列表 | **坑点**：`scalars()` 只取每行第 1 列，`title` 会被丢弃 |
| `session.execute(select(Book)).mappings().all()` | `{"Book": <Book>}` | 映射的值依然是 `Book` 实体 |

---

## 3. 选型决策表与 `text()` 安全边界

### 常见场景怎么选

| 业务需求 | 推荐入口 | 原因 |
|---|---|---|
| 查出记录后修改属性、操作关联集合再提交 | **ORM 实体** | 利用 Session 脏检查与工作单元自动生成 `UPDATE` |
| 列表/下拉框只要少数字段，纯展示 | **ORM 列** / Core / `text()` | 避免构造无用实体，也不受 `DetachedInstanceError` 困扰 |
| 字典列表批量插入、单条 `UPDATE` 改整批行 | **Core**（或 ORM 批量 DML） | 不必逐行实例化 Python 对象 |
| 复杂聚合报表、多表统计、CTE | **Core / `text()`** | 结果不对应任何单一实体模型 |
| 数据库特有语法（如 `EXPLAIN`）或已有 SQL | **`text()`** | 语义直白，不必强行套 ORM |

### `text()` 防 SQL 注入红线

绝不能用 f-string 把用户输入拼进 SQL 文本，必须固定 SQL 结构并单独传绑定参数：

```python
# 危险：用户输入可篡改 SQL 结构，造成 SQL 注入
# text(f"SELECT id FROM books WHERE title = '{title}'")

# 安全：:title 是绑定参数占位符，值由 execute() 独立传入
stmt = text("SELECT id FROM books WHERE title = :title")
connection.execute(stmt, {"title": title})
```

- ORM / Core 的 `.where(Book.title == title)` 会自动生成绑定参数，无需手写 `:title`。
- **动态表名/列名不能用 `:param` 绑定**：如果 SQL 结构确实需要动态切换（如排序字段），必须通过受控白名单映射后再拼接。

---

## 4. 七个高频场景最小实现

### ① ORM 实体：按主键查询并改名

```python
def rename_book(book_id: int, new_title: str) -> None:
    with SessionLocal() as session:
        book = session.scalar(select(Book).where(Book.id == book_id))
        if book is None:
            raise ValueError("图书不存在")
        book.title = new_title   # Session 自动跟踪属性变化
        session.commit()         # flush 自动生成 UPDATE
```

### ② ORM 列：返回轻量下拉选项

```python
def list_book_options() -> list[dict[str, object]]:
    with SessionLocal() as session:
        rows = session.execute(
            select(Book.id, Book.title).order_by(Book.id)
        ).mappings().all()
        return [{"id": row["id"], "title": row["title"]} for row in rows]
```

### ③ Core 批量插入：直接传字典列表

```python
def bulk_insert_notes(book_id: int, contents: list[str]) -> None:
    if not contents:  # 空列表提前返回，避免发出无效写入
        return

    notes_table = RelationshipBase.metadata.tables["reading_notes"]
    rows = [{"book_id": book_id, "content": text, "rating": None} for text in contents]

    with engine.begin() as connection:
        connection.execute(insert(notes_table), rows)
```

> ORM 本身也支持批量 DML，性能不能单凭 API 名称臆断；另外，绕过 Session 直接用 `engine` 批量写入/更新时，**不会自动同步同一流程里已加载在内存中的 ORM 对象属性**，避免混用或记得显式刷新。

### ④ Core 批量更新：一条 SQL 清空整本书的评分

```python
def clear_ratings(book_id: int) -> None:
    notes_table = RelationshipBase.metadata.tables["reading_notes"]
    with engine.begin() as connection:
        connection.execute(
            update(notes_table)
            .where(notes_table.c.book_id == book_id)
            .values(rating=None)
        )
```

### ⑤ `text()` 数据库诊断：查看执行计划

```python
def explain_book_query(book_id: int) -> list[str]:
    stmt = text("EXPLAIN SELECT id, title FROM books WHERE id = :book_id")
    with engine.connect() as connection:
        return connection.execute(stmt, {"book_id": book_id}).scalars().all()
```

### ⑥ `text()` 统计报表：统计每本书的笔记数

```python
def count_notes_by_book() -> list[dict[str, object]]:
    stmt = text("""
        SELECT b.id, b.title, COUNT(n.id) AS note_count
        FROM books b
        LEFT JOIN reading_notes n ON n.book_id = b.id
        GROUP BY b.id, b.title
        ORDER BY b.id
    """)
    with engine.connect() as connection:
        rows = connection.execute(stmt).mappings().all()
        return [dict(row) for row in rows]
```

> **聚合细节**：`LEFT JOIN` 后必须用 `COUNT(n.id)` 而不是 `COUNT(*)`——无笔记的书在左连接后会生成一行 `n.id IS NULL`，`COUNT(n.id)` 才会正确返回 `0`，`COUNT(*)` 会误算成 `1`。

### ⑦ `text()` 映射回 ORM 实体

已有固定可信 SQL，但查出来后仍希望交给 Session 跟踪修改，可用 `from_statement()`：

```python
def load_book_by_sql(session: Session, book_id: int) -> Book | None:
    stmt = select(Book).from_statement(
        text("SELECT id, title FROM books WHERE id = :book_id")
    )
    return session.scalar(stmt, {"book_id": book_id})
```

使用前提：SQL 固定可信、参数用 `:param` 绑定、选出的列满足 `Book` 映射要求，且调用方后续确实需要实体状态管理。

---

## 5. 常见坑点

### 坑 1：只展示两列却加载整张表的 ORM 实体

列表页只需要 `id` 和 `title`，如果写 `select(Book)`，SQLAlchemy 会把大文本列全查回来，再把每一行封装成受 Session 追踪的 ORM 实体，既占内存又多耗 CPU。轻量展示应改用部分列查询：

```python
# ❌ 拉回整行大字段并创建完整 ORM 实体
books = session.scalars(select(Book)).all()

# ✅ 只查需要的两列，返回轻量只读字典视图
rows = session.execute(select(Book.id, Book.title)).mappings().all()
```

### 坑 2：误以为 Core 只能读不能写

Core 同样提供完整的 `insert()`、`update()`、`delete()` DML 语句，而且非常适合批量写、以及像 PostgreSQL `ON CONFLICT DO NOTHING` 这类方言特性——它和 ORM 的区别只在于**不维护 Python 层的对象身份映射与脏检查**。

### 坑 3：对多列查询误调 `.scalars()`，后面的列静默消失

`.scalars()` 只提取每一行的**第 1 列**！对多列查询调 `.scalars()` 不会报错，但第 2 列之后的字段全丢了：

```python
# ❌ 只拿到一串 Book.id，title 被静默丢弃
session.scalars(select(Book.id, Book.title)).all()

# ✅ 多列查询用 .all()（拿 Row 元组）或 .mappings().all()（拿类字典视图）
session.execute(select(Book.id, Book.title)).mappings().all()
```

### 坑 4：在 `text()` 里用 f-string 拼用户输入

```python
# ❌ 严重 SQL 注入漏洞
session.execute(text(f"SELECT * FROM books WHERE title = '{user_input}'"))

# ✅ 固定 SQL 骨架 + :param 参数化绑定
session.execute(text("SELECT * FROM books WHERE title = :title"), {"title": user_input})
```

### 坑 5：盲目认为 ORM 永远比 Core 或原生 SQL “高级”

三层入口是同一套工具箱里的不同扳手，不是高低等级之分：需要对象追踪和关系导航用 ORM；需要批量 DML、精准部分列或方言特性用 Core；需要复杂窗口函数、CTE 或数据库特有诊断语句就直写参数化 `text()`。

---

## 对应脚本与资料

- 练习脚本（见 [阶段 2 运行入口](README.md#统一运行入口)）：
  - [21_orm_core_sql_choice.py](../unit-2/21_orm_core_sql_choice.py)（三层入口对比）· [22_partial_columns.py](../unit-2/22_partial_columns.py)（部分列读取）
- 参考：[SQLAlchemy 2.1：选择 ORM 实体、列与 Textual SQL](https://docs.sqlalchemy.org/en/21/orm/queryguide/select.html) · [ORM 批量 DML](https://docs.sqlalchemy.org/en/21/orm/queryguide/dml.html)
