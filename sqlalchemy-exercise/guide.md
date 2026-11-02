# SQLAlchemy 2.x 学习讲义（M2 · 三卷）

> 本讲义对应[学习路线](学习路线.md)的 **M2（SQLAlchemy 三卷）**：卷一 入门使用（SQLite + PostgreSQL 双库口径）、卷二 高级特性（固定 PostgreSQL）、卷三 搭配 FastAPI（固定 PostgreSQL）。**不含 MySQL。**
>
> 定位：学完 SQL（M1）之后、进入 ORM 时的**可复习、可运行**讲义。学习顺序是：先用 SQLite 跑通全部示例，再在卷一把同一套脚本换 PostgreSQL 重跑（双库对比）；卷二固定 PostgreSQL，卷三把书单接入 FastAPI。三卷都属于 M2 的前进条件（见[学习路线](学习路线.md)），只是展开顺序有先后。

## 怎么用这份讲义

- **三卷顺序**：卷一全部标【必做】，先以独立脚本 + SQLite 动手，卷一下半段换 PostgreSQL 重跑；卷二、卷三标【后置学习】——卷一双库通过后顺序展开。三卷都在 M2 前进条件验收范围内（卷1 双库脚本、卷2 迁移与高级特性、卷3 FastAPI 集成），不是可做可不做。
- **边讲边带你写**：配合本讲义的独立脚本放在本目录 `scripts/` 下，按你的选择不预先写全；文中标"对应脚本"处是预留的文件名和动手要求，进入动手时我在对话里带你逐节写出。卷一的动手主线（第 9 节书单脚本）同理。
- **亲手运行**：每个带代码的段落，动手时都要亲手敲一遍、跑一遍，并回看笔记。讲义末尾声明了所有片段的验证环境。

## 版本快照（2026-11-02 核对）

| 组件 | 版本 | 说明 |
|---|---|---|
| SQLAlchemy | **2.0.55** | PyPI 稳定线最新（实测 `pip index versions sqlalchemy` → LATEST 2.0.55）。本讲义全部片段在该版本实测通过。官方文档 `latest` 已切换至 2.1 系列（2.1.6，2026-10-21 展示），2.1 保持 2.0-style API，本讲义写法同样适用；PyPI 上 2.1 当前仅到 beta（2.1.0b3），`uv add "sqlalchemy>=2.0"` 会取得 2.0.55 |
| Alembic | **1.20.1** | 第 10 节迁移流程（init / revision --autogenerate / upgrade head）已实测跑通 |
| PostgreSQL 驱动 psycopg | **3.3.6** | `uv add "psycopg[binary]"`；卷一下半段换库时安装并使用，另需本机 PostgreSQL |
| SQLite 驱动 | Python 内置 | 无需额外安装 |
| Python | 3.10+ | 沙箱验证环境 3.10.12 |
| 教程入口 | `docs.sqlalchemy.org/en/latest/tutorial/` | 当前重定向至 2.1 文档线；与 2.0 对应的稳定文档在 `docs.sqlalchemy.org/en/20/` |

---

# 卷一 · 入门使用

## 1. 为什么要有 ORM【必做】

你在 M1 里是直接写 SQL 的：`SELECT ... FROM users WHERE id = ?`。这件事在应用代码里有几个固定麻烦：

- 结果是一行一行的字符串或元组，你要自己按列名取值、转类型，容易写错索引。
- SQL 字符串是拼出来的，占位符写错、列名写错要到运行时才报。
- 一个 Python 对象（比如一个"用户"）和它的关联数据（它的书）要用多行、多表拼起来，代码里全是转换逻辑。

SQLAlchemy 的 ORM（Object-Relational Mapper）在中间加了一层映射：

```text
Python 类 User  <--映射-->  数据库表 users
Python 对象 user  <--对应--> 表里的一行
```

你操作 Python 对象，SQLAlchemy 负责生成和发送 SQL、把结果行转回对象。但**它不是把 SQL 藏起来**：你要能打印、看懂它生成的 SQL，因为查错、调优、写复杂查询时，最终仍然回到你 M1 学过的 SQL 语义。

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

## 2. 环境与最小骨架【必做】

### 2.1 安装

SQLAlchemy 本身不含数据库驱动，驱动按数据库选装：

```bash
cd sqlalchemy-exercise
uv init                         # 目录里还没有 pyproject.toml 时初始化项目；已有则跳过
uv add "sqlalchemy>=2.0"        # SQLAlchemy 2.x（本讲义验证版本 2.0.55）
# SQLite 驱动内置在 Python 标准库里，所以入门阶段装这一行就能开始。

uv add "psycopg[binary]"        # PostgreSQL 驱动（卷一下半段换库时使用；先在本机起好 PostgreSQL）
```

装完自检（应打印出 2.0.55 或更高的小版本）：

```bash
uv run python -c "import sqlalchemy; print(sqlalchemy.__version__)"
```

### 2.2 三行最小骨架

下面的片段是你每写一个 SQLAlchemy 脚本都会有的开头。先记住 `create_engine`、`DeclarativeBase`、`Session` 三个名字分别是干什么的，具体含义第 3、4 节展开。

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session

engine = create_engine("sqlite:///app.db")   # 1. 连接工厂

class Base(DeclarativeBase):                 # 2. 所有模型的公共基类
    pass

with Session(engine) as session:             # 3. 工作区
    ...
```

> `sqlite:///app.db` 三斜杠后面是**相对路径**：`app.db` 会落在你运行脚本时所在的目录，换个目录运行就会悄悄开出一个新的空库文件。想固定位置就写绝对路径（四斜杠），如 `sqlite:////Users/you/path/app.db`。后面各节示例都指向 `app.db`，所以建议始终在同一个目录（`scripts/`）里运行。

## 3. 模型与表【必做】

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

> 可空性：`Mapped[str]` 表示非空，`Mapped[str | None]` 表示可空。数据库列是否可空由类型注解 + `nullable=` 一起决定。这一点和 M1 里你写的 `NOT NULL` 是对应的。

### 3.2 与 M1 的约束一一对应

你 M1 学过的约束，在模型里都有对应写法：

| M1 / SQL | 模型写法 | 说明 |
|---|---|---|
| 主键 | `mapped_column(primary_key=True)` | 一行一个唯一身份 |
| `NOT NULL` | `Mapped[str]`（不加 `\| None`）或 `nullable=False` | 必填 |
| `UNIQUE` | `unique=True` | 单个列唯一 |
| 多列唯一 | `__table_args__ = (UniqueConstraint("a", "b"),)` | 组合唯一 |
| 默认值 | `default=`（Python 端）或 `server_default=`（数据库端） | 见下 |
| 检查约束 | `CheckConstraint("credits >= 0")` | 值域约束 |

默认值有两个概念，别混：

```python
class Member(Base):
    __tablename__ = "members"
    id: Mapped[int] = mapped_column(primary_key=True)
    # default：由 Python 在 INSERT 时填值，不进入表结构
    credits: Mapped[int] = mapped_column(default=0)
    # server_default：由数据库在表结构里定义 DEFAULT，DDL 里能看到
    level: Mapped[str] = mapped_column(String(20), server_default="standard")
```

区别：`default=` 只存在于应用层，你手动在别的工具里插一行，它不会生效；`server_default=` 写进 `CREATE TABLE`，任何写入方式都生效。实测生成的 DDL 里能直接看到它：

```sql
CREATE TABLE members (
    id INTEGER NOT NULL,
    credits INTEGER NOT NULL,
    level VARCHAR(20) DEFAULT 'standard' NOT NULL,   -- server_default 进了 DDL
    PRIMARY KEY (id)
)
```

### 3.3 create_all 建表

模型写好之后，可以一次性生成所有表：

```python
Base.metadata.create_all(engine)
```

它只做一件事：对**尚不存在**的表发 `CREATE TABLE`。表已经存在时不会改结构、不会加新列。所以它适合"早期实验"；要改已存在的表，就得用卷二第 10 节的 Alembic。这一条是路线里写死的：`create_all()` 只允许早期实验，删库重建不进入项目流程。

### 3.4 动手

对应脚本 `scripts/01_models_and_create.py`。要求：定义 `User`（含 `name`、可空 `email`）和 `Book`（含 `title`、外键到 `User`），`create_all` 建表后，用 Python 的 `sqlite3` 模块（或你顺手的工具）查看表结构，确认列类型和约束和你想的一致。

## 4. Engine、Session 与事务【必做】

### 4.1 Engine 只管连接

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

这是 M2 前进条件里明说要能解释的一条。记住三个动作：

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
from sqlalchemy import select   # 本节的查询要新导入它

# 第一次运行
engine = create_engine("sqlite:///app.db")
with Session(engine) as s:
    s.add(User(name="Ada")); s.commit()

# 第二次运行（新进程、新 engine、新 Session）
engine = create_engine("sqlite:///app.db")
with Session(engine) as s:
    print(s.scalars(select(User)).all())   # 还是能读到 Ada
```

（`User` 沿用第 3.1 节的模型定义；照抄前先确认模型类在同一个文件里。）

这正是前进条件"关闭程序后重新运行，确认数据仍存在"要你亲手验证的。

### 4.5 动手

对应 `scripts/02_session_transaction.py`。要求：用 `echo=True` 建一个 engine，观察 `add` → `flush` → `commit` 每一步打印的 SQL；然后故意只 `flush` 不 `commit` 就退出，重新运行脚本确认那行数据不在——再补上 `commit`，重新运行确认数据在了。

## 5. 查询：select() 与结果形状【必做】

### 5.1 2.x 风格 select()

SQLAlchemy 2.x 用 `select()` 构造查询，用 `session.execute(...)` 执行：

```python
from sqlalchemy import select

stmt = select(User).where(User.name == "Ada").order_by(User.id)
rows = session.scalars(stmt).all()   # -> list[User]
```

和 1.x 的 `session.query(User)` 是两套风格，不要混用。本讲义只用 `select()`。

### 5.2 结果形状：Scalar、Row、多行

这对应前进条件里"说明返回的是对象、标量还是多行结果"。`session.execute(stmt)` 返回 `Result`，用不同方法取：

```python
# 一个对象（或 None）
user = session.scalar(select(User).where(User.name == "Ada"))

# 按主键取一个对象（最常用的快捷方式，等于 WHERE id = ...）
user = session.get(User, 1)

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
- 排序要稳定：如果排序键有重复值（两个人都叫 Ada），分页结果可能不稳定。这是从 M1 带过来的教训，在 ORM 里同样成立。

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

对应 `scripts/03_select.py`。要求：插入几条不同名字、部分无 email 的用户；分别用 `scalar` / `scalars().all()` / `execute` 多列三种方式取结果；把一条带 `where` + `order_by` 的语句编译成 SQL 打印出来，和 M1 手写 SQL 对照。

## 6. relationship()：对象导航【必做】

### 6.1 外键负责"数据怎么关联"，relationship 负责"对象怎么导航"

这是前进条件里反复强调的一句话。先看 M1 你会的写法，再看 ORM 怎么加导航：

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    books: Mapped[list["Book"]] = relationship(back_populates="owner")

class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    owner: Mapped["User | None"] = relationship(back_populates="books")
```

- 数据库层面：`owner_id` 外键决定"Book 属于哪个 User"。没有它，两张表之间就没有约束关联。
- 对象层面：`book.owner` 能直接拿到 User 对象，`user.books` 能拿到 Book 列表。这叫导航。
- `back_populates` 把双向导航连接起来：给 `book.owner` 赋值，`user.books` 也会同步看到它。
- `Mapped[list["Book"]]` 里的字符串 `"Book"` 是前向引用——类还没定义完时先写名字，2.0 支持。

两个概念职责不同，最容易的误解是"定义了 relationship 就不用管外键了"——**relationship 不会替你建外键，也不会替代 JOIN**。JOIN 是查询手段，relationship 是对象导航手段。

### 6.2 双向同步与"登记"的坑

`back_populates` 让两侧导航保持同步：给 `book.owner` 赋值，`user.books` 里也能看到它；往 `user.books` 里 append，`book.owner` 也会指回来。

但 2.0 有一个重要行为变更，网上很多旧教程还按 1.x 写，跟着抄会踩坑：**给新对象赋 `owner=u` 并不会自动把它加进 Session**（2.0 起反向级联默认关闭）。拿查询出来的用户加书为例（实测 2.0.55）：

```python
u = session.scalar(select(User).where(User.name == "Ada"))  # u 已在 Session 里

# 踩坑写法：只赋 owner=u，不 add
b = Book(title="SQL 入门", owner=u)  # b.owner 指向 u 了，但 b 没"登记"进 Session
session.commit()                     # SAWarning，书不落库！

# 可靠写法 1：显式 add（推荐，最直白）
b = Book(title="SQL 入门", owner=u)
session.add(b)

# 可靠写法 2：挂到已登记对象的集合上
b = Book(title="SQL 入门")
u.books.append(b)                    # flush 时随 u 一起被保存
```

一个例外：如果 `u` 本身也是新建的（还没 add），那么 `session.add(u)` 会把 `u.books` 里关联的新书**一起**保存（级联 save-update）。

记忆口诀：**新建的对象要"登记"进 Session**——要么显式 `session.add(b)`，要么挂在某个已登记对象的 relationship 集合里；只给 relationship 赋个值不算登记。

### 6.3 动手

对应 `scripts/04_relationship.py`。要求：建一个用户、给他加两本书；从 `user.books` 和 `book.owner` 两个方向确认都能导航到对方；打印访问 `user.books` 时实际发出的 SQL（你会看到它在访问时才查询，这是卷二第 14 节的铺垫）。

## 7. 增删改查与失败路径【必做】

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

自增主键在 INSERT 之前拿不到：`s.add(u)` 之后 `u.id` 还是 `None`，`s.flush()`（或 `commit()`）之后才变成数据库给的真实 id。第 9 节书单脚本的 `create_user() -> int` 要返回新 id，靠的就是这个时机——在 flush 之后、commit 之前取。

### 7.2 约束失败与回滚

M1 里的 `UNIQUE`、外键约束在 ORM 下依然由数据库强制执行。违反时抛 `IntegrityError`：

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

这也对应前进条件"故意制造唯一约束或外键失败，观察回滚后 Session 如何继续安全使用"。

### 7.3 动手

对应 `scripts/05_crud_and_failures.py`。要求：故意插一个重复 email 触发 `IntegrityError`，观察异常、执行 `rollback()`，再确认 Session 还能正常插入另一条数据；再造一个外键失败（book 的 owner_id 指向不存在的用户），看它的异常类型和唯一约束失败有什么不同。

## 8. SQLite 与 PostgreSQL：双库口径【必做（写法）】

入门卷覆盖双库，学习顺序是**先在 SQLite 跑通，再换 PostgreSQL 重跑**：先在 SQLite 上完成全部脚本，然后在本机起一个 PostgreSQL，把同一套代码换 URL 重跑，逐项验证下面的差异。代码写法几乎不变，差异集中在"URL + 方言 + 驱动 + 类型翻译"。

### 8.1 两类 URL

```text
# SQLite：文件；内存库用 :memory:
sqlite:///app.db
sqlite:///:memory:

# PostgreSQL：psycopg（v3）驱动
postgresql+psycopg://user:pass@localhost:5432/mydb
```

格式统一是 `方言+驱动://用户名:密码@主机:端口/库名`。SQLite 没有主机和端口，所以写法不同。

### 8.2 连接参数

```python
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql+psycopg://user:pass@localhost:5432/mydb",
    echo=False,
    pool_pre_ping=True,   # 连接取出前先探活，避免拿到失效连接
)
```

`pool_pre_ping=True` 是真实项目里常见的稳妥参数。连接池大小等调优属于卷二，这里不展开。

### 8.3 方言差异会体现在生成的 SQL 里

同一个模型，编译到不同方言会得到不同 SQL。最直观的是**建表 DDL 里自增主键的类型**（实测输出）：

```sql
-- SQLite：INTEGER PRIMARY KEY（自增由 SQLite 的行号机制隐含）
CREATE TABLE t (
    id INTEGER NOT NULL,
    name VARCHAR(50) NOT NULL,
    PRIMARY KEY (id)
)

-- PostgreSQL：SERIAL（数据库端真正的自增序列）
CREATE TABLE t (
    id SERIAL NOT NULL,
    name VARCHAR(50) NOT NULL,
    PRIMARY KEY (id)
)
```

同一条 `select()` 编译到两种方言，常规语句经常一模一样——差异更多出现在类型（如自增、布尔、JSON）、DDL 和少量函数上。这正是"代码写法几乎不变，但要会看生成的 SQL"的含义。

对应脚本 `scripts/07_dialects.py`：用 `CreateTable(...).compile(dialect=...)` 把 `User`/`Book` 的建表语句分别编译成 SQLite 和 PostgreSQL 两个版本，找出差异列出来。

编译对照只是"纸上"差异；**换库重跑**把它变成"手上"差异：本机起好 PostgreSQL 后，把书单脚本的 URL 换成 `postgresql+psycopg://...` 重跑，逐项记录——连接地址与驱动安装、Boolean/DateTime/JSON 的真实表结构、字符串比较大小写、upsert（`ON CONFLICT`）、插入后取自增 ID（`RETURNING`）、事务中的 DDL 能否回滚、默认隔离级别。M2 前进条件"SQLite 与 PostgreSQL 三处以上差异、各举一个亲手验证的例子"就从这份记录里来。

## 9. 动手主线：独立书单脚本【必做】

把前面 2～8 节串起来，就是卷一（M2）的动手主线。按你的选择（边讲边带你写），这里只给**最小骨架**，完整实现等进入 M2 动手时，我在对话里带你一步步写。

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

对照卷一的验收项，逐项验证：

- 创建用户、添加书本、按用户列书、修改状态、删除。
- 关闭进程重新运行，SQLite 文件里的数据还在。
- 故意制造唯一约束（重名用户）或外键失败（book 指向不存在的用户），观察回滚。
- 打印并解释一条 ORM 查询对应的 SQL。
- 本机起 PostgreSQL，把同一脚本换 URL 重跑，按第 8 节核对点逐项记录差异。

本节脚本是卷一的动手成果，以你自己的实现和运行结果为准。动手时先从 `create_user` 开始，我会从你当前的代码继续、一次推进一层。

---

# 卷二 · 高级特性（固定 PostgreSQL）

> 本卷全部为【后置学习】：卷一双库通过后展开，是 M2 前进条件的一部分（卷2 迁移与高级特性在验收范围，见[学习路线](学习路线.md)）。

## 10. 表结构迁移：Alembic【后置学习】

第 3.3 节说过 `create_all()` 不会改已存在的表。到了求职项目，表结构要**版本化地**修改，这就是 Alembic：

- 它把每次结构变更写成一个迁移脚本（`ALTER TABLE ...` 之类）。
- `alembic revision --autogenerate` 会比对模型和数据库，**生成候选迁移**——候选不等于正确，必须人工审查。
- 生产上从不 `create_all()`、从不删库重建，而是逐版本 `alembic upgrade head`。

最小流程（已按 Alembic 1.20.1 + SQLite 实测跑通；PostgreSQL 只换 URL）：

```bash
alembic init alembic                 # 1. 生成 alembic/ 目录和 alembic.ini
# 2. 改 alembic.ini 里的连接串：
#    sqlalchemy.url = sqlite:///mig.db   （PostgreSQL 换成 postgresql+psycopg://...）
# 3. 改 alembic/env.py：把 target_metadata 指向你的模型
#    import models
#    target_metadata = models.Base.metadata

alembic revision --autogenerate -m "init"   # 4. 比对生成候选迁移
alembic upgrade head                          # 5. 应用到数据库
```

跑完 `upgrade head` 后，数据库里除了你的表，还会多一张 `alembic_version` 表，记录当前停在哪一个迁移版本——这就是"版本化"的含义。

两条纪律：**autogenerate 生成的脚本必须逐行审查**（它无法替你判断重命名、类型变更的语义）；**迁移脚本一旦发布就不改旧脚本**，只追加新版本。

## 11. 事务进阶【后置学习】

卷一的第 4 节是事务的地基。进阶阶段要补三块认知：

1. **事务边界**：`Session` 的"一次事务"从第一条 SQL 开始，到 `commit()`/`rollback()` 或 Session 关闭结束。`flush()` 会提前发 SQL 但不结束事务——利用这一点，你可以在提交前检查 flush 之后的自动生成值（如自增 id）。
2. **长事务是反模式**：一个事务从"读"到"写"拖得越长，锁和连接被占越久。实践中倾向"短事务"：一次请求 = 一次明确的提交/回滚。
3. **隔离级别**：不同隔离级别决定并发事务能看到彼此的多少改动（脏读、不可重复读、幻读）。PostgreSQL 默认 READ COMMITTED，对多数业务足够。这个概念到 M3 真正并发写数据时再展开，现在只建立名词。

## 12. 批量与性能【后置学习】

单条 `add` 循环在数据量大时很慢，因为每行都要走一遍 ORM 的全套流程。三种批量手段（均已实测）：

```python
# 1) add_all：一次登记多个对象（还是 ORM 流程，但减少开销）
with Session(engine) as s:
    s.add_all([Item(name="a"), Item(name="b"), Item(name="c")])
    s.commit()

# 2) 批量 INSERT：跳过 ORM，直接按参数列表发一条 executemany
with Session(engine) as s:
    s.execute(insert(Item), [{"name": "x"}, {"name": "y"}, {"name": "z"}])
    s.commit()

# 3) 批量 UPDATE 有两条规则（实测踩过的坑）：
#    规则 A：多条参数 = 按主键逐行定位，每条参数必须带主键值
with Session(engine) as s:
    s.execute(update(Item),
              [{"id": 1, "price": 5}, {"id": 2, "price": 6}],
              execution_options={"synchronize_session": None})
    s.commit()

#    规则 B：单条参数 + WHERE = 广播，所有匹配行改成同一值
with Session(engine) as s:
    s.execute(update(Item).where(Item.name.in_(["x", "y"])), {"price": 9},
              execution_options={"synchronize_session": None})
    s.commit()
```

`execution_options={"synchronize_session": None}` 告诉 SQLAlchemy：这些批量语句不尝试同步 Session 里已加载的对象（批量路径做不到也不该做），你对自己"库里改了、Session 里的旧对象可能过期"负责。多参数 + WHERE 的组合会直接报 `InvalidRequestError`——这是设计限制，不是 bug。

分页上，`LIMIT/OFFSET` 越翻越慢（数据库仍要扫过前面所有行）；数据量大时用 keyset 分页（记住上一页最后一条的排序键，`WHERE (id > :last_id) ORDER BY id LIMIT n`）。概念先立住，M3 有真实分页场景再落地。

## 13. 原生 SQL：text()【后置学习】

ORM 生成不了、或你已经有一份验证过的 SQL 时，用 `text()` 直接执行：

```python
from sqlalchemy import text

# 查询（参数绑定用 :名字 占位，值以字典传入，绝不拼字符串）
with Session(engine) as s:
    rows = s.execute(
        text("SELECT name FROM items WHERE price >= :p"), {"p": 5}
    ).all()
    # -> [('a',), ('b',)]
```

`text()` 是对 M1 手写 SQL 的兼容出口，不是主路。能用 `select()` 表达的查询就用 `select()`，这样筛选条件才能复用、才受方言保护。

## 14. N+1 与加载策略【后置学习】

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

本讲义不展开所有加载策略（`selectinload` / `joinedload` 等各有利弊），也不要求你背。M2 阶段只做到：**能在 `echo=True` 下认出 N+1**，并知道"有 eager loading 这种手段"即可。路线里的原话是"延迟加载、批量加载和 N+1 只在实际出现时补充"。

## 15. PostgreSQL 方言特性与异步选型【后置学习】

两个到 M3 会遇见的选题，这里只定调：

- **PostgreSQL 类型**：迁移到 PostgreSQL 后你会用到 `JSONB`（结构化数据 + 索引）、`ARRAY`、`UUID`、`TIMESTAMP WITH TIME ZONE` 等类型，`pgvector` 向量类型留给 M5 RAG。到时候按里程碑启动时的版本快照核对，不提前展开。
- **异步**：SQLAlchemy 有 `AsyncEngine`/`AsyncSession`，但它解决的是"高并发长连接"这类特定问题，换来的复杂度（异步传染、驱动限制、调试难度）对入门级作品不划算。**默认同步；只有出现明确并发瓶颈时才局部引入，不同步转全异步**（见 `TODO(ASYNC-LOCAL)`）。

---

# 卷三 · 搭配 FastAPI（固定 PostgreSQL）

> 本卷全部为【后置学习】：卷一、卷二通过后展开，是 M2 前进条件的一部分（卷3 FastAPI 集成在验收范围）。规矩不变：**先脱离 FastAPI 理解 ORM**，别把模型、Session、路由和事务混成一个概念；理解本卷需要你先在独立脚本里彻底搞懂卷一第 4 节。

## 16. 每请求一个 Session【后置学习】

FastAPI 里常用依赖注入，每个请求开一个 Session，用完关闭：

```python
def get_session():
    with Session(engine) as session:
        yield session
```

本卷代码片段均已按 FastAPI 0.162.0 + SQLAlchemy 2.0.55 实测跑通；动手时如距 2026-11-02 核对超过一个月，先按 `TODO(API-SNAPSHOT-M2)` 的口径重新核对版本。

## 17. 路由里用它【后置学习】

```python
@app.get("/users/{user_id}")
def read_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404)
    return {"id": user.id, "name": user.name}
```

实测：`/users/1` 返回 `200 {'id': 1, 'name': 'Ada'}`；不存在的 id 返回 `404 {'detail': 'Not Found'}`。

## 18. 两个关键原则【后置学习】

1. **不要在多个请求之间共享一个 Session**。Session 不是线程安全的，也不是全局缓存；全局共享会把 A 请求的改动漏到 B 请求里。每请求一个 Session、用完关闭。
2. **一个请求内的写操作，明确 commit 边界**。谁负责 commit（服务层还是依赖）是设计决策，但必须明确，不能让"某个异常之后到底提交没提交"变成悬案。
3. **Pydantic 模型与 ORM 模型分开**。ORM 对象只在数据访问层活动，接口对外返回什么字段、什么类型由 Pydantic 模型决定；不要让 Pydantic 模型去继承 ORM 基类，也不要随手把 ORM 对象整个当响应返回。这样表结构变化不会直接泄漏到 API 契约。

## 19. 与 M3 求职项目的关系【后置学习】

- 卷3 的书单集成放在 `fastapi-exercise/backend/memory-sqlalchemy/`；M3 建求职项目（个人数据中枢）时，模型、Session 用法照搬卷一的写法，结构变更走第 10 节的 Alembic。
- 认证、审计等 M3 专属内容在 M3 的资料与讲义里展开，本卷不预写；本卷只要求用 pytest 覆盖书单的正常路径与失败路径。

---

## 附录 A · 常见误用速查

| 误用 | 后果 | 正解 |
|---|---|---|
| 到处 `create_engine` | 连接池散落、资源不可控 | 一个进程一个 Engine |
| 把 Session 当全局变量 | 跨请求串数据、并发错乱 | 请求级 Session，用完关闭 |
| 定义了 relationship 就以为不用外键/JOIN | 关联数据根本查不对 | 外键是数据约束，JOIN 是查询手段 |
| 改了属性就以为已保存 | 重启后数据丢失 | `commit()` 才真正提交 |
| 给新对象只赋 `owner=u` 不 add | SAWarning，书不落库（2.0 反向级联默认关闭） | 显式 `session.add(b)`，或挂到已登记对象上 `u.books.append(b)` |
| `IntegrityError` 后不 rollback 继续用 | 后续操作报莫名错误 | 先 `rollback()` 再继续 |
| 循环里访问 relationship | N+1 查询，慢 | 认出 N+1，按需用 eager loading |
| 用 `create_all()` 改已存在的表 | 新列、新约束根本不生效 | 结构变更走 Alembic 迁移 |
| 批量 update 多参数不带主键 | 直接报 `InvalidRequestError` | 按主键逐行，或单参数 + WHERE 广播，并 `synchronize_session=None` |

## 附录 B · 与知识全景、路线的关系

- 本讲义是 M2 的**详细讲义**；[Python 学习知识全景](Python学习知识全景.md) 的 M2 概念卡片是**卡片**，两者互补：卡片查"这个概念的边界和误用"，讲义看"完整可运行的写法"。概念卡片重建见 `TODO(KNOWLEDGE-M2)`。
- M2 的**前进条件**以[学习路线](学习路线.md)为准：三卷练习按三层验收通过（卷1 双库脚本、卷2 迁移与高级特性、卷3 FastAPI 集成与测试）。本讲义的三卷顺序就是学习顺序，不改变验收范围。
- 标【后置学习】的卷二、卷三同样在验收范围内，只是排在卷一之后展开。

## 附录 C · 来源与验证版本

- [SQLAlchemy Unified Tutorial](https://docs.sqlalchemy.org/en/latest/tutorial/)（latest 当前指向 2.1 文档线；2.0 稳定文档见 https://docs.sqlalchemy.org/en/20/ ）
- [SQLAlchemy ORM Quickstart](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)
- [SQLAlchemy Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [psycopg 3 文档](https://www.psycopg.org/psycopg3/docs/)

**验证声明（2026-11-02）**：本讲义所有代码片段均在以下环境实际运行通过——Python 3.10.12、SQLAlchemy 2.0.55（PyPI 稳定线最新；官方 `latest` 文档已展示 2.1.6，PyPI 上 2.1 仅至 2.1.0b3 beta，本讲义写法对 2.1 同样适用）、Alembic 1.20.1（`init`/`revision --autogenerate`/`upgrade head` 全流程在 SQLite 实测）、FastAPI 0.162.0（卷三依赖注入片段实测）。PostgreSQL 相关内容为 URL 写法与方言编译验证（`CreateTable`/`select` 编译对照），未连接真实 PostgreSQL 服务。动手前如距本次核对超过一个月，按 `TODO(API-SNAPSHOT-M2)` 重新核对版本。
