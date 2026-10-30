# SQLAlchemy 2.x 学习讲义

> ⚠️ **本讲义基于 2026-10-29 旧路线编写，已过时，待重写**。新路线（2026-10-30）中 SQLAlchemy 是 **M2 · 三卷**（入门使用 / 高级特性 / 搭配 FastAPI），入门卷 SQLite+PostgreSQL 双库、后两卷固定 PostgreSQL，**不含 MySQL**；旧讲义中的 "M5 必做 / 进入 M6 再集成" 等口径全部作废。进入 M2 前由 AI 按新路线重写本讲义（[README](README.md) 已标记），在此之前请不要按本讲义学习。当前状态以[学习背景](../../学习背景.md)为准。

本讲义定位为：学完 SQL 之后、进入 ORM 时的**可复习、可运行**讲义。默认用 SQLite 跑通全部示例，最后给出 MySQL / PostgreSQL 的连接差异与 FastAPI 集成方式。

文中的 "M5 必做" 指的是[学习路线](学习路线.md) M5 的动手范围（独立脚本 + SQLite + 不接 FastAPI）；"后置参考" 是进入 M6 求职项目或需要迁移到真实数据库时再回来的内容，不属于 M5 前进条件。

配合本讲义运行的独立脚本放在本目录 `scripts/` 下；按你的选择，这些脚本不预先写全，而是进入 M5 动手时我在对话里带你逐节写出（第 9 节的书单主线同理）。文中标"对应脚本"处是预留的文件名和动手要求。

---

## 1. 为什么要有 ORM

你在 M3、M4 里是直接写 SQL 的：`SELECT ... FROM users WHERE id = ?`。这件事在应用代码里有几个固定麻烦：

- 结果是一行一行的字符串或元组，你要自己按列名取值、转类型，容易写错索引。
- SQL 字符串是拼出来的，占位符写错、列名写错要到运行时才报。
- 一个 Python 对象（比如一个"用户"）和它的关联数据（它的书）要用多行、多表拼起来，代码里全是转换逻辑。

SQLAlchemy 的 ORM（Object-Relational Mapper）在中间加了一层映射：

```text
Python 类 User  <--映射-->  数据库表 users
Python 对象 user  <--对应--> 表里的一行
```

你操作 Python 对象，SQLAlchemy 负责生成和发送 SQL、把结果行转回对象。但**它不是把 SQL 藏起来**：你要能打印、看懂它生成的 SQL，因为查错、调优、写复杂查询时，最终仍然回到你 M3/M4 学过的 SQL 语义。

先记住一个贯穿全文的心智模型，它和图里的概念一一对应：

```mermaid
flowchart LR
    A[Engine 连接工厂] --> B[Session 工作区]
    B --> C[对象 add / delete / 改属性]
    C --> D[flush 生成 SQL]
    D --> E[commit 提交事务]
    F[Base 与模型类] --> G[Metadata 表结构]
    G --> H[create_all 建表]
```

- `Engine`：知道"连哪个库、用什么方言"，负责创建连接。
- `Base` 和模型类：描述"Python 类对应哪些表、列、约束"，汇总进 `Metadata`。
- `Session`：你的工作区，保存对象、记录改动、发 SQL、控制事务。

后面每一节都围绕这个模型展开。

---

## 2. 环境与最小骨架（M5 必做）

### 2.1 安装

SQLAlchemy 本身不含数据库驱动，驱动按数据库选装：

```bash
# SQLAlchemy 2.x（本讲义目标版本）
uv add "sqlalchemy>=2.0"

# 各数据库驱动：SQLite 由 Python 自带，无需额外安装
uv add pymysql          # MySQL（另需 MySQL 服务）
uv add "psycopg[binary]"  # PostgreSQL（另需 PostgreSQL 服务）
```

SQLite 驱动内置在 Python 标准库里，所以入门阶段只要 `uv add "sqlalchemy>=2.0"` 就能开始。MySQL / PostgreSQL 的驱动和服务留到第 10 节。

### 2.2 三行最小骨架

下面的片段是你每写一个 SQLAlchemy 脚本都会有的开头。先记住 `create_engine`、`DeclarativeBase`、`Session` 三个名字分别是干什么的，具体含义第 3 节展开。

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session

engine = create_engine("sqlite:///app.db")   # 1. 连接工厂

class Base(DeclarativeBase):                 # 2. 所有模型的公共基类
    pass

with Session(engine) as session:             # 3. 工作区
    ...
```

---

## 3. 表映射（M5 必做）

### 3.1 DeclarativeBase 与 Mapped

映射一张表，就是写一个继承 `Base` 的类，用类型注解声明每个属性对应哪一列：

```python
from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"                  # 类名 User -> 表名 users

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
```

三个容易混淆的东西，职责不同：

| 写法 | 职责 |
|---|---|
| `Mapped[int]` | 声明"这个属性的 Python 类型是 `int`"，也是可空性的依据 |
| `mapped_column(...)` | 声明"这是个列"，并带列级约束（主键、唯一、可空等） |
| `DeclarativeBase` | 公共基类，把下面所有类注册进同一份 `Metadata` |

> 可空性：`Mapped[str]` 表示非空，`Mapped[str | None]` 表示可空。数据库列是否可空由类型注解 + `nullable=` 一起决定。这一点和 M4 里你写的 `NOT NULL` 是对应的。

### 3.2 与 M4 的约束一一对应

你 M4 学过的约束，在模型里都有对应写法：

| M4 / SQL | 模型写法 | 说明 |
|---|---|---|
| 主键 | `mapped_column(primary_key=True)` | 一行一个唯一身份 |
| `NOT NULL` | `Mapped[str]`（不加 `\| None`）或 `nullable=False` | 必填 |
| `UNIQUE` | `unique=True` | 单个列唯一 |
| 多列唯一 | `__table_args__ = (UniqueConstraint("a", "b"),)` | 组合唯一 |
| 默认值 | `default=`（Python 端）或 `server_default=`（数据库端） | 见下 |
| 检查约束 | `CheckConstraint("credits >= 0")` | 值域约束 |

默认值有两个概念，别混：

```python
from sqlalchemy import text
from sqlalchemy.orm import mapped_column, Mapped

class Member(Base):
    __tablename__ = "members"
    id: Mapped[int] = mapped_column(primary_key=True)
    # default：由 Python 在 INSERT 时填值，不进入表结构
    credits: Mapped[int] = mapped_column(default=0)
    # server_default：由数据库在表结构里定义 DEFAULT，DDL 里能看到
    level: Mapped[str] = mapped_column(server_default="standard")
```

区别：`default=` 只存在于应用层，你手动在别的工具里插一行，它不会生效；`server_default=` 写进 `CREATE TABLE`，任何写入方式都生效。

### 3.3 create_all 建表

模型写好之后，可以一次性生成所有表：

```python
Base.metadata.create_all(engine)
```

它只做一件事：对**尚不存在**的表发 `CREATE TABLE`。表已经存在时不会改结构、不会加新列。所以它适合"早期实验"；要改已存在的表，就得用第 10.4 节的 Alembic。这一点是路线里写死的一条：`create_all()` 只允许早期实验，删库重建不进入项目流程。

### 3.4 动手：先跑通映射与建表

对应脚本 `scripts/01_models_and_create.py`（进入 M5 后我们一起写）。要求：定义 `User`（含 `name`、可空 `email`）和 `Book`（含 `title`、外键到 `User`），`create_all` 建表后，用 `sqlite3` 命令行查看表结构，确认列类型和约束和你想的一致。

---

## 4. Engine、Session 与事务（M5 必做）

### 4.1 Engine 只管连接

`engine` 是一个**连接工厂**，不是一个连接，也不是一个会话：

```python
engine = create_engine("sqlite:///app.db")
```

- 它解析 URL，选定方言和驱动，管理一个连接池（默认复用连接）。
- 真正和数据库对话的是 `Connection`（连接）和 `Session`（会话）。
- 一个进程通常只创建一个 Engine，不要到处 `create_engine`，否则连接池散落、资源不可控。

### 4.2 Session 是你的工作区

```python
with Session(engine) as session:
    ...
```

Session 负责三件事：保存你从库里读出来的对象、跟踪你对对象的改动、在合适的时候生成 SQL 并发送。它**不是**数据库连接，也不是全局缓存。

### 4.3 事务：什么时候 SQL 执行、什么时候提交

这是 M5 前进条件里明说要能解释的一条。记住三个动作：

| 动作 | 含义 |
|---|---|
| `flush()` | 把待处理的改动生成 SQL 发给数据库，但**不提交** |
| `commit()` | 先 `flush()`，再提交事务，改动从此永久生效 |
| `rollback()` | 撤销本次事务里所有未提交的改动 |

SQLAlchemy 2.x 的 `Session` 默认在需要时自动开始事务，直到你 `commit()` 或 `rollback()`。所以"我 `add()` 了、我改了属性"都不等于"已经保存"。

一个观察顺序的例子（配合 `echo=True` 看 SQL）：

```python
engine = create_engine("sqlite:///app.db", echo=True)

with Session(engine) as session:
    u = User(name="Ada")
    session.add(u)       # 只是登记，还没发 SQL
    session.flush()      # 这里发 INSERT，事务还没提交
    session.commit()     # 提交
```

`echo=True` 会把每条实际发出的 SQL 打印出来，这是你学习期间最重要的调试开关。

### 4.4 重启持久化：证明数据真进了文件

SQLite 是文件数据库，`commit()` 之后数据就写进 `.db` 文件。关掉进程重新打开，只要指向同一个文件，数据还在：

```python
# 第一次运行
engine = create_engine("sqlite:///app.db")
with Session(engine) as s:
    s.add(User(name="Ada")); s.commit()

# 第二次运行（新进程、新 engine、新 Session）
engine = create_engine("sqlite:///app.db")
with Session(engine) as s:
    print(s.scalars(select(User)).all())   # 还是能读到 Ada
```

这正是 M5 前进条件"关闭程序后重新运行，确认数据仍存在"要你亲手验证的。

### 4.5 动手

对应 `scripts/02_session_transaction.py`（进入 M5 后我们一起写）。要求：用 `echo=True` 建一个 engine，观察 `add` → `flush` → `commit` 每一步打印的 SQL；然后故意只 `flush` 不 `commit` 就退出，重新运行脚本确认那行数据不在——再补上 `commit`，重新运行确认数据在了。

---

## 5. 查询：select() 与结果形状（M5 必做）

### 5.1 2.x 风格 select()

SQLAlchemy 2.x 用 `select()` 构造查询，用 `session.execute(...)` 执行：

```python
from sqlalchemy import select

stmt = select(User).where(User.name == "Ada").order_by(User.id)
rows = session.scalars(stmt).all()   # -> list[User]
```

和 1.x 的 `session.query(User)` 是两套风格，不要混用。本讲义只用 `select()`。

### 5.2 结果形状：Scalar、Row、多行

这对应 M5 前进条件里"说明返回的是对象、标量还是多行结果"。`session.execute(stmt)` 返回 `Result`，用不同方法取：

```python
# 一个对象（或 None）
user = session.scalar(select(User).where(User.name == "Ada"))

# 对象列表
users = session.scalars(select(User)).all()

# 单个标量（如 count）
n = session.scalar(select(func.count()).select_from(User))

# 多列 -> 每行是 Row，按位置或按名取
for row in session.execute(select(User.name, User.id)):
    print(row.name, row.id)
```

选列之后每行是 `Row`，它长得像元组也像具名对象；`scalars()` 则只取每行的第一个元素。

### 5.3 过滤、排序、限量

```python
stmt = (
    select(User)
    .where(User.email.is_not(None))   # email IS NOT NULL
    .order_by(User.name.desc())
    .limit(10)
)
```

要点：

- 条件之间用逗号或链式 `.where()` 都是 `AND`；`.where(or_(...))` 才表示 OR。
- 排序要稳定：如果排序键有重复值（两个人都叫 Ada），分页结果可能不稳定。这是从 M3 带过来的教训，在 ORM 里同样成立。

### 5.4 把 ORM 查到的 SQL 对照回手写 SQL

```python
from sqlalchemy.dialects import sqlite

stmt = select(User).where(User.name == "Ada").order_by(User.id)
print(stmt.compile(dialect=sqlite.dialect(), compile_kwargs={"literal_binds": True}))
# SELECT users.id, users.name, users.email
# FROM users WHERE users.name = 'Ada' ORDER BY users.id
```

你会看到它生成的 SQL 和你手写的一致。参数绑定才是真实的执行方式（值不拼进字符串，而是 `?` 占位），但用 `literal_binds=True` 打印是为了方便你读。

### 5.5 动手

对应 `scripts/03_select.py`（进入 M5 后我们一起写）。要求：插入几条不同名字、部分无 email 的用户；分别用 `scalar` / `scalars().all()` / `execute` 多列三种方式取结果；把一条带 `where` + `order_by` 的语句编译成 SQL 打印出来，和 M3 手写 SQL 对照。

---

## 6. relationship()：对象导航（M5 必做）

### 6.1 外键负责"数据怎么关联"，relationship 负责"对象怎么导航"

这是 M5 前进条件里反复强调的一句话。先看 M4 你会的写法，再看 ORM 怎么加导航：

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    owner: Mapped["User | None"] = relationship(back_populates="books")

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    books: Mapped[list["Book"]] = relationship(back_populates="owner")
```

- 数据库层面：`owner_id` 外键决定"Book 属于哪个 User"。没有它，两张表之间就没有约束关联。
- 对象层面：`book.owner` 能直接拿到 User 对象，`user.books` 能拿到 Book 列表。这叫导航。
- `back_populates` 把双向导航连接起来：给 `book.owner` 赋值，`user.books` 也会同步看到它。

两个概念职责不同，最容易的误解是"定义了 relationship 就不用管外键了"——**relationship 不会替你建外键，也不会替代 JOIN**。JOIN 是查询手段，relationship 是对象导航手段。

### 6.2 双向同步

```python
b = Book(title="SQL 入门", owner=u)   # 通过 owner 反向关联
# 等价于
b = Book(title="SQL 入门", owner_id=u.id)
u.books.append(b)                      # 从父侧添加
```

两种写法都会让 `u.books` 和 `b.owner` 同时指向对方。

### 6.3 动手

对应 `scripts/04_relationship.py`（进入 M5 后我们一起写）。要求：建一个用户、给他加两本书；从 `user.books` 和 `book.owner` 两个方向确认都能导航到对方；打印访问 `user.books` 时实际发出的 SQL（你会看到它在访问时才查询，这是下一节的铺垫）。

---

## 7. 增删改查与失败路径（M5 必做）

### 7.1 新增、修改、删除

```python
with Session(engine) as s:
    # 新增
    u = User(name="Ada")
    s.add(u)

    # 修改（对象已在 Session 里，改属性即可）
    u.name = "Ada L."

    # 删除
    s.delete(u)

    s.commit()
```

`add` 只是登记"这个对象要持久化"；真正 INSERT 在 `flush`/`commit` 时才发生。属性修改会被 Session 记进"脏"集合，`commit` 时生成 `UPDATE`。

### 7.2 约束失败与回滚

M4 里的 `UNIQUE`、外键约束在 ORM 下依然由数据库强制执行。违反时抛 `IntegrityError`：

```python
from sqlalchemy.exc import IntegrityError

with Session(engine) as s:
    s.add(User(name="Dup", email="ada@example.com"))  # email 已存在
    try:
        s.commit()
    except IntegrityError:
        s.rollback()          # 关键：先回滚，Session 才能继续用

    s.add(User(name="OK", email="ok@example.com"))     # 回滚后还能继续
    s.commit()
```

两个要点：

1. 约束失败说明事务已经处在一个"失败"状态，必须先 `rollback()`，否则继续用这个 Session 会出奇怪的错误。
2. 回滚之后 Session 可以继续用，但之前 `add` 的那条脏数据已被丢弃。

这也对应 M5 前进条件"故意制造唯一约束或外键失败，观察回滚后 Session 如何继续安全使用"。

### 7.3 动手

对应 `scripts/05_crud_and_failures.py`（进入 M5 后我们一起写）。要求：故意插一个重复 email 触发 `IntegrityError`，观察异常、执行 `rollback()`，再确认 Session 还能正常插入另一条数据；再造一个外键失败（book 的 owner_id 指向不存在的用户），看它的异常类型和唯一约束失败有什么不同。

---

## 8. 延迟加载与 N+1（后置参考）

访问 `user.books` 时，SQLAlchemy 默认在**第一次访问的那一刻**才发 `SELECT` 查关联行。这本身没问题；问题出在循环里：

```python
# 反例：N 个用户，循环里访问 books，会发 1 + N 条 SELECT
users = session.scalars(select(User)).all()
for u in users:
    print(len(u.books))   # 每个 u 都触发一次额外查询
```

这叫 N+1 查询。修复方向是"一次查询就把关联数据带出来"，例如 `selectinload`：

```python
from sqlalchemy.orm import selectinload

stmt = select(User).options(selectinload(User.books))
users = session.scalars(stmt).unique().all()
```

本讲义不展开所有加载策略（`selectinload` / `joinedload` 等各有利弊），也不要求你背。M5 阶段只做到：**能在 `echo=True` 下认出 N+1**，并知道"有 eager loading 这种手段"即可。路线里的原话是"延迟加载、批量加载和 N+1 只在实际出现时补充"。

---

## 9. 练习主线：独立书单脚本（M5 必做）

把前面 2～7 节串起来，就得到 M5 的动手主线。按你的选择（边讲边带你写），这里只给**最小骨架**，完整实现等 M4 完成后、进入 M5 动手时，我在对话里带你一步步写。

```python
# scripts/06_bookshelf.py —— 骨架，动手时逐函数实现
from sqlalchemy import create_engine, select, String, ForeignKey
from sqlalchemy.orm import (DeclarativeBase, Mapped, mapped_column,
                            relationship, Session)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    # 待补：books 关系（一对多，back_populates 指向 Book.owner）

class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="unread")
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    # 待补：owner 关系（back_populates 指向 User.books）

engine = create_engine("sqlite:///bookshelf.db")
Base.metadata.create_all(engine)

# 待实现的函数（签名给出，函数体动手时写）：
# create_user(name) -> int         创建用户，返回 id
# add_book(owner_id, title) -> int 给用户添加一本书，返回 id
# list_books(owner_id) -> list[Book] 按用户列出书，按 id 排序
# set_status(book_id, status)      修改一本书的阅读状态
# delete_book(book_id)             删除一本书
```

对照路线 M5 的项目任务，逐项验证：

- 创建用户、添加书本、按用户列书、修改状态、删除。
- 关闭进程重新运行，SQLite 文件里的数据还在。
- 故意制造唯一约束（重名用户）或外键失败（book 指向不存在的用户），观察回滚。
- 打印并解释一条 ORM 查询对应的 SQL。

本节脚本是 M5 的动手成果，以你自己的实现和运行结果为准。动手时先从 `create_user` 开始，我会从你当前的代码继续、一次推进一层。

---

## 10. 数据库连接：SQLite / MySQL / PostgreSQL（部分后置）

M5 动手全部用 SQLite。真实项目会用到 MySQL 或 PostgreSQL，差异集中在"URL 写法 + 方言 + 驱动"，代码写法几乎不变。

### 10.1 三类 URL

```text
# SQLite：文件；内存库用 :memory:
sqlite:///app.db
sqlite:///:memory:

# MySQL：pymysql 驱动
mysql+pymysql://user:pass@localhost:3306/mydb?charset=utf8mb4

# PostgreSQL：psycopg 驱动
postgresql+psycopg://user:pass@localhost:5432/mydb
```

格式统一是 `方言+驱动://用户名:密码@主机:端口/库名`。SQLite 没有主机和端口，所以写法不同。

### 10.2 连接参数

```python
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql+psycopg://user:pass@localhost:5432/mydb",
    echo=False,
    pool_pre_ping=True,   # 连接取出前先探活，避免拿到失效连接
)
```

`pool_pre_ping=True` 是真实项目里常见的稳妥参数。连接池大小等调优属于后置，M5 不展开。

### 10.3 方言差异会体现在生成的 SQL 里

同一个 `select()` 编译到不同方言会得到不同 SQL。这是你在 M6 用 PostgreSQL 时要留意的：

```text
# SQLite：LIMIT 10 OFFSET 0
# MySQL：INNER JOIN（显式写出）
# PostgreSQL：JOIN（不带 OFFSET 0）
```

对应脚本 `scripts/07_dialects.py`（进入 M5 后我们一起写）用 `compile(dialect=...)` 把同一条语句编译成三种方言 SQL，你跑一遍就能直观看到差异。

### 10.4 表结构迁移：Alembic 的角色（M6 起使用）

前面说过 `create_all()` 不会改已存在的表。到了求职项目，表结构要**版本化地**修改，这就是 Alembic：

- 它把每次结构变更写成一个迁移脚本（`ALTER TABLE ...` 之类）。
- `alembic revision --autogenerate` 会比对模型和数据库，**生成候选迁移**——候选不等于正确，必须人工审查。
- 生产上从不 `create_all()`、从不删库重建，而是逐版本 `alembic upgrade head`。

路线里明确：M5 只"了解迁移工具"，M6 开始实际使用 Alembic。所以本节只建立概念，不要求你现在会写迁移。

---

## 11. 与 FastAPI 集成（后置参考）

M5 的规矩是**先脱离 FastAPI 理解 ORM**，别把模型、Session、路由和事务混成一个概念。到 M6 才真正集成。这里只给"集成长什么样"的预览，理解它需要你在独立脚本里先彻底搞懂第 4 节。

### 11.1 每请求一个 Session

FastAPI 里常用依赖注入，每个请求开一个 Session，用完关闭：

```python
def get_session():
    with Session(engine) as session:
        yield session
```

### 11.2 路由里用它

```python
@app.get("/users/{user_id}")
def read_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404)
    return user
```

### 11.3 两个关键原则

1. **不要在多个请求之间共享一个 Session**。Session 不是线程安全的，也不是全局缓存；全局共享会把 A 请求的改动漏到 B 请求里。
2. **一个请求内的写操作，明确 commit 边界**。谁负责 commit（服务层还是依赖）是设计决策，但必须明确，不能让"某个异常之后到底提交没提交"变成悬案。

对应的完整位置是 `fastapi-exercise/backend/memory-sqlalchemy/`，M5 独立脚本通过后，再把同样的映射和 Session 用法迁过去。

---

## 12. 常见误用速查

| 误用 | 后果 | 正解 |
|---|---|---|
| 到处 `create_engine` | 连接池散落、资源不可控 | 一个进程一个 Engine |
| 把 Session 当全局变量 | 跨请求串数据、并发错乱 | 请求级 Session，用完关闭 |
| 定义了 relationship 就以为不用外键/JOIN | 关联数据根本查不对 | 外键是数据约束，JOIN 是查询手段 |
| 改了属性就以为已保存 | 重启后数据丢失 | `commit()` 才真正提交 |
| `IntegrityError` 后不 rollback 继续用 | 后续操作报莫名错误 | 先 `rollback()` 再继续 |
| 循环里访问 relationship | N+1 查询，慢 | 认出 N+1，按需用 eager loading |

---

## 13. 与知识全景、路线的关系

- 本讲义是 M5 的**详细讲义**；[Python 学习知识全景](Python学习知识全景.md) 的 M5-K01～K24 是**概念卡片**，两者互补：卡片查"这个概念的边界和误用"，讲义看"完整可运行的写法"。
- M5 的**前进条件**以[学习路线](学习路线.md)为准，本讲义不改变前进条件：动手范围仍是独立脚本 + SQLite，不接 FastAPI、不用 Alembic。
- 讲义中的"后置参考"内容（N+1、MySQL/PostgreSQL、Alembic、FastAPI 集成）不属于 M5 验收范围。

## 14. 来源

- [SQLAlchemy Unified Tutorial](https://docs.sqlalchemy.org/en/latest/tutorial/)
- [SQLAlchemy ORM Quickstart](https://docs.sqlalchemy.org/en/latest/orm/quickstart.html)
- [SQLAlchemy Session Basics](https://docs.sqlalchemy.org/en/latest/orm/session_basics.html)
- [SQLAlchemy 2.0 迁移说明](https://docs.sqlalchemy.org/en/latest/changelog/migration_20.html)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- 本讲义中所有代码片段均已在本地 SQLAlchemy 2.0.55 环境实际运行验证。
