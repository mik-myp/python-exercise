# SQLAlchemy 2.x 随堂讲义（M2 · 三阶段）

最近更新：2026-11-03（随视频重新规划，见 ADR 0007）。

本讲义是 M2 的**随堂讲义**：章节号与[学习过程](学习过程.md)的单元号 1:1 对齐。主线是 **M2-08 视频（Core 段）+ 官方教程（ORM 段）**，本讲义负责把两者落成可复习、可运行的写法与验收点。每个单元带写当回合写成详尽正文，详尽验收线是——**只看本讲义就能独立重做该单元脚本，并说清为什么**。标【待带写】的单元进入时再逐节写全。

## 三阶段与脚本

| 阶段 | 主题 | 数据库 | 单元 |
|---|---|---|---|
| 阶段1 · 会用 | Core 段（Engine→原生 SQL→Core 表→CRUD→join）→ with → ORM 段（模型→Session→查询→关系→CRUD）→ 双库 | SQLite → PostgreSQL | 1~13 |
| 阶段2 · 正确用 | 迁移、事务进阶、批量、原生 SQL、N+1、方言 | PostgreSQL | 14~19 |
| 阶段3 · 接 FastAPI 上生产 | 每请求一个 Session、集成与测试 | PostgreSQL | 20~22 |

脚本统一放在 `scripts/` 下，从 `scripts/` 目录运行。

## 视频与讲义的关系（先读这段）

- 视频 M2-08 是一条 **Core 路线**：`create_engine` → `text()`/`execute()`（无 `with`）→ `MetaData`/`Table`/`Column` → Core 增删改查 → `ForeignKey`/join。阶段1 单元 1~4 跟着它的顺序走。
- 视频里的写法有几处要修正，讲义在对应单元标注：`name str, age int` 不是 SQL 类型（应为 `TEXT`/`INTEGER`）；驱动是 `psycopg2`（我们用 `psycopg3`）；`session.execute(text(...))` 是混搭，认识即可；全程无 `with` 也无 `close`，单元 5 专门补官方的 `with` 写法。
- 视频不覆盖 ORM（`DeclarativeBase`/`Mapped`/`relationship`），ORM 段（单元 6~10）改用官方教程 + M2-09/M2-06 视频为主线。

# 阶段1 · 会用（SQLite → PostgreSQL 双库）

## 单元1 · Engine、连接与原生 SQL【详写】

### 1.1 create_engine 是惰性的

```python
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///mydatabase.db", echo=True)
```

- `sqlite:///mydatabase.db`：三个斜杠表示"相对当前进程工作目录"的 SQLite 文件。
- `echo=True`：打印 SQLAlchemy 实际发出的 SQL 和事务边界（BEGIN/COMMIT/ROLLBACK），不发 SQL 时什么都不打印。
- **创建 engine 不连接、不发 SQL、不建文件**。它只做三件事：解析 URL、选定方言与驱动、准备好一个连接池。真正动手的是下面拿到的 `Connection`。

### 1.2 用 Connection 跑原生 SQL（先不用 with）

视频起步是显式连接，每一步都看得见：

```python
conn = engine.connect()
conn.execute(text("CREATE TABLE IF NOT EXISTS people (name TEXT, age INTEGER)"))
conn.commit()
conn.close()
```

- `engine.connect()` 从连接池**借**一条连接（此刻才真正建立；SQLite 的 `.db` 文件这时才被创建）。
- `text("...")` 把字符串标记成一条 SQL 语句；`conn.execute(...)` 执行它并返回一个 `Result`。
- 没有 `with` 时，**你必须自己 `commit()`（提交事务）和 `close()`（把连接还给池）**。漏了 `commit`，数据不会落盘；漏了 `close`，连接一直被占着。

> 视频原写法是 `CREATE TABLE ... (name str, age int)`：`str`/`int` 不是 SQL 类型。SQLite 类型亲和性宽松所以不报错，但换成 PostgreSQL 会直接报错。本讲义统一写 `TEXT`/`INTEGER`。

### 1.3 读 echo 日志

跑一遍上面的脚本，按顺序在日志里找这三件事，能对上就说明你懂了：

1. `BEGIN`（事务开始）出现在第一次执行之前；
2. `CREATE TABLE`、`INSERT` 等 SQL 由哪一行代码触发；
3. `COMMIT` 由 `conn.commit()` 触发；没有它，退出时才会看到回滚/断开。

### 1.4 Session 混搭初见（认识即可）

视频紧接着出现了这个写法：

```python
from sqlalchemy.orm import Session

session = Session(engine)
session.execute(text('INSERT INTO people (name, age) VALUES ("Mike", 30)'))
session.commit()
```

- `Session` 也能执行原生 text SQL，但它**本职是 ORM 的工作区**（单元 7 才会真正用它 `add` 对象）。
- 这里只记一件事：Session 内部也靠 `Connection` 干活。这段"用 Session 跑原生 SQL"是混搭写法，**认识即可，不是主线**。

### 1.5 为什么视频不用 with（预告单元 5）

- 不用 `with` 是 SQLAlchemy 的合法"commit-as-you-go"显式风格，代价是 commit/close 都要自己记得做；视频里连 `close()` 都省了，连接会一直占着池直到进程退出。
- 官方推荐的写法是 `with engine.connect() as conn:`——退出块自动归还连接、未提交事务自动回滚。**单元 5 专门补这一课**，之后所有脚本统一用 `with`。

### 1.6 动手：`scripts/00_engine.py`

写一个无 `with` 的脚本（先跟视频、显式看每一步）：建 engine（echo=True）→ `connect()` → `text()` 建表 → 插两行 → `select` 回来打印 → 显式 `commit()` 和 `close()`。跑完用 `echo` 日志对照 1.3 的三件事。

### 1.7 验收

只看本节，能独立完成并说清：为什么 `create_engine` 那一行不打印 SQL；`text()`/`execute()` 各干什么；没有 `with` 时漏掉 `commit` 或 `close` 分别会怎样。

## 单元2 · Core 表定义【待带写】

目标：`MetaData`/`Table`/`Column` 定义表、`primary_key`/`nullable` 约束、`meta.create_all()` 建表；切换到 PostgreSQL（URL 用 `postgresql+psycopg://`，替换视频的 psycopg2）。脚本 `01_core_tables.py`。

## 单元3 · Core CRUD【待带写】

目标：`insert`（方法式 `people.insert().values(...)` 与函数式 `insert(people).values(...)`）、`select().where()`、`fetchall()`、`update`、`delete`。脚本 `02_core_crud.py`。

## 单元4 · Core 关系与 join【待带写】

目标：`ForeignKey('people.id')`、第二张表、`people.join(things, people.c.id == things.c.owner)`、`with_only_columns`、`select_from`。脚本 `03_core_join.py`。

## 单元5 · with 与连接管理【待带写】

目标：`with engine.connect()`、`engine.begin()`、自动回滚与回池；对照视频无 `with` 的代价，此后统一 `with`。脚本 `04_with_connection.py`。

## 单元6 · ORM 模型【待带写】

目标：`DeclarativeBase`/`Mapped`/`mapped_column` 参数逐项讲透（nullable/primary_key/unique/index/default/server_default/onupdate/ForeignKey）；同一张 `people` 表对照单元 2 的 Core 写法。脚本 `05_orm_models.py`。

## 单元7 · ORM Session 与事务【待带写】

目标：`add`/`flush`/`commit`/`rollback` 每一步发不发 SQL、数据去哪了，`with Session` 的自动 ROLLBACK，重启进程后数据为何还在。脚本 `06_orm_session.py`。

## 单元8 · ORM 查询与结果形状【待带写】

目标：2.x 风格 `select()`，区分 `scalar`/`scalars().all()`/`execute` 多列返回形状，`where/order_by/limit`、`func.count`；对照单元 3。脚本 `07_orm_select.py`。

## 单元9 · ORM relationship【待带写】

目标：`ForeignKey` 管约束、`relationship` 管导航，二者配对；`back_populates`、`lazy` 时机；对照单元 4 的 Core join。脚本 `08_orm_relationship.py`。

## 单元10 · ORM CRUD 与失败路径【待带写】

目标：增删改；故意制造唯一约束/外键失败，观察 `IntegrityError`、`rollback()` 后 Session 是否还能继续用。脚本 `09_orm_crud.py`。

## 单元11 · 双库口径【待带写】

目标：以视频 SQLite→PostgreSQL 切换为素材；`sqlite://` 与 `postgresql+psycopg://`、类型翻译、方言差异；psycopg3 替换 psycopg2。脚本 `10_dialects.py`。

## 单元12 · 书单主线（ORM 综合）【待带写】

目标：把 6~10 单元串成 `create_user/add_book/list/set_status/delete` 独立书单脚本。脚本 `11_bookshelf.py`（分两天）。

## 单元13 · 换 PostgreSQL 双库重跑【待带写】

目标：psycopg 安装、URL 换库、重跑 00~09、逐条核对 7 个差异点。脚本重跑 `11_bookshelf.py`。

# 阶段2 · 正确用（PostgreSQL，SQL 主线收尾后）

## 单元14 · Alembic 迁移【待带写】
## 单元15 · 事务边界进阶【待带写】
## 单元16 · 批量与性能【待带写】
## 单元17 · 原生 SQL：text()【待带写】
## 单元18 · N+1 与 selectinload【待带写】
## 单元19 · 方言特性与异步选型【待带写】

# 阶段3 · 接 FastAPI 上生产（PostgreSQL）

## 单元20 · 每请求一个 Session【待带写】
## 单元21 · 书单迁入 FastAPI + pytest【待带写】
## 单元22 · M2 验收【待带写】

## 附录 A · 常见误用速查

（随带写过程出现的易混点逐单元回填到正文，不在附录重复堆列表。）

## 附录 B · 与知识全景、路线的关系

- 本讲义是 M2 的详细讲义；[Python 学习知识全景](../Python学习知识全景.md) 的 M2 概念卡片是卡片，两者互补。概念卡片重建见 `TODO(KNOWLEDGE-M2)`。
- M2 前进条件以[学习路线](../学习路线.md)为准，本讲义三阶段顺序即学习顺序，不改变验收范围。

## 附录 C · 来源与验证版本

| 组件 | 版本 | 说明 |
|---|---|---|
| SQLAlchemy | 2.1.6 | 主线视频 M2-08 为 2.0 风格；API 行为以官方文档为准 |
| Alembic | 1.20.1 | 单元 14 使用 |
| psycopg | 3.3.6 | 单元 11 换库时安装（视频用 psycopg2，本路线统一 psycopg3） |
| SQLite 驱动 | Python 内置 | 单元 1~10 使用 |
| Python | 3.11+ | 本仓库基线 3.13 |
| 教程入口 | `docs.sqlalchemy.org/en/latest/tutorial/` | ORM 段官方核对入口 |
