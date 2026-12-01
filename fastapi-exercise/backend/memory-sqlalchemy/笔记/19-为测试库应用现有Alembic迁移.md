# Memory v2 · 19：为测试库应用现有 Alembic 迁移

最近更新：2026-12-01

上一小步已经确认，独立测试连接能连到 `memory_v2_test`。
2026-11-30 迁移前只读核对时，测试库 `public` 下没有表，现有迁移的最新版本是 `9dfa25c224fa`。

本次复用 [已有的首版迁移](../alembic/versions/9dfa25c224fa_init_core_tables.py)，让测试库拥有应用需要的表结构。
迁移已由你亲手执行；随后只读确认 6 张表已创建，数据库版本与本地迁移头一致。下面保留操作过程与核查结果。

| 当前要分清的事 | 处理方式 |
|---|---|
| 两个数据库需要相同的表结构 | 复用同一套迁移文件 |
| Alembic 应该连接哪个库 | 由当前 `env.py` 的接线决定 |
| 本次临时切到测试库 | 在独立进程中设置 `DATABASE_URL` |

## 1. 换数据库，为什么还用同一份迁移

迁移文件保存的是建表、改表的步骤。
本次迁移前，开发库已经执行过这些步骤，测试库还没有执行，所以两个库当时的表结构不同。

Alembic 通过目标数据库中的 `alembic_version` 表记录当前迁移版本。
同一份迁移文件，可以分别应用到开发库和测试库，各自记录各自的执行进度。

当前只需要执行已有迁移的 `upgrade()`，把测试库推进到 `head`。
`head` 指迁移链的最新版本；本项目目前只有一个迁移头，就是 `9dfa25c224fa`。

| 操作 | 这次是否需要 |
|---|---|
| `revision --autogenerate` | 不需要，没有新增模型变更 |
| `upgrade head` | 需要，把已有迁移应用到测试库 |

执行迁移会在测试库中创建表和约束，不会复制开发库的用户、标签或书架数据。

## 2. 先看当前项目怎样决定连接地址

[alembic/env.py](../alembic/env.py) 中有这两处接线，下面是相关摘录：

```python
from app.db import DATABASE_URL, Base

config.set_main_option("sqlalchemy.url", DATABASE_URL)
```

[app/db.py](../app/db.py) 则先加载 `.env`，再读取进程环境中的 `DATABASE_URL`。
因此，本项目的 Alembic 最后使用的是 `app.db.DATABASE_URL` 的值。

> **只改 `alembic.ini` 的 URL 不会切库。** 当前 `env.py` 会用应用读到的 `DATABASE_URL` 覆盖它。

直接运行平常的 `uv run alembic upgrade head`，也不会因为存在 `TEST_DATABASE_URL` 就自动使用测试库。
当前 `env.py` 没有读取这个配置名。

## 3. 用独立进程临时指定测试库

这次先读取并校验 `TEST_DATABASE_URL`，然后在同一个 Python 进程里执行：

```python
os.environ["DATABASE_URL"] = raw_url
```

`os.getenv(...)` 是读取进程环境变量，`os.environ[...] = ...` 是设置进程环境变量。
这里把测试库地址放到应用原本会读取的配置名下面。

这行代码不写 `.env` 文件，也不改变父级终端的配置。
当前 Python 进程结束后，这次临时设置随之结束；已经运行的应用进程也不会被它切换数据库。

接下来，Alembic 加载 `env.py`，并在导入应用模块时第一次载入 `app.db`。
虽然 `app.db` 又调用了 `load_dotenv(...)`，但它默认不覆盖进程里已有的变量，所以仍会读到刚才指定的测试库地址。

```text
读取并校验 TEST_DATABASE_URL
  → 设置当前进程的 DATABASE_URL
  → 调用 Alembic upgrade
  → env.py 加载应用模块
  → app.db 读取已设置的 DATABASE_URL
  → Alembic 连接 memory_v2_test 并执行已有迁移
```

> **设置顺序不能倒。** 要在应用模块第一次被导入之前设置环境变量。
> `app.db` 已经读取的字符串和创建的 Engine，不会因为后面修改 `os.environ` 就自动更新。

### 第一次导入时，就会执行模块里的顶层代码

Python 第一次导入 `app.db` 时，会执行其中的顶层语句，包括下面这两行。这里摘录的是当前实际代码：

```python
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)
```

第一行把当时读到的连接字符串保存到 `DATABASE_URL`，第二行用这个字符串配置 Engine。
如果当时环境里还是开发库地址，创建出来的 Engine 就会使用开发库的连接配置。

随后修改 `os.environ["DATABASE_URL"]`，不会重新执行上面两行。
已保存的字符串和已创建的 Engine 都保留原值；普通的重复导入也不会重新初始化这个模块。

所以要先设置测试库地址，再让 `app.db` 首次加载，使它第一次初始化时就读到测试配置。

## 4. 在终端亲手执行迁移

先进入 Memory v2 项目根目录：

```bash
cd /Users/mikmyp/Documents/code-projects/python-exercise/fastapi-exercise/backend/memory-sqlalchemy
```

下面整块在终端执行。本次会写入隔离测试库 `memory_v2_test`，先保留连接前的库名校验。
不需要新增脚本文件，也不修改开发库配置。

```bash
uv run python - <<'PY'
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

# 1. 读取测试配置，先确认允许迁移的目标库
load_dotenv(Path.cwd() / ".env")
raw_url = os.getenv("TEST_DATABASE_URL")
if not raw_url:
    raise RuntimeError("TEST_DATABASE_URL 不存在")

test_url = make_url(raw_url)
if (
    test_url.get_backend_name() != "postgresql"
    or test_url.database != "memory_v2_test"
):
    raise RuntimeError("本次只允许迁移 PostgreSQL 的 memory_v2_test")

# 2. 在应用模块被导入前，临时设置本进程的连接地址
os.environ["DATABASE_URL"] = raw_url
print("迁移目标库：", test_url.database, flush=True)

# 3. 应用现有迁移，并在同一进程里查询当前版本
config = Config("alembic.ini")
command.upgrade(config, "head")
command.current(config)
PY
```

### 终端外壳怎样把代码交给 Python

`uv run python -` 中的 `-` 表示让 Python 从标准输入读取代码。
`<<'PY'` 到最后单独一行的 `PY`，把中间的多行文字交给 Python，不需要先存成 `.py` 文件。

这里的 `PY` 只是结束标记，最后一行要顶格写。
开头给标记加单引号，是让 shell 原样传递中间的内容，不展开其中的 `$变量` 等写法。

这次通过终端输入代码，所以用 `Path.cwd()` 取得当前工作目录，再定位 `.env`。
此前测试文件用 `Path(__file__)` 定位文件自身，两种写法对应的执行位置不同。

### 这次新增的 Alembic 调用

| 写法 | 作用 |
|---|---|
| `Config("alembic.ini")` | 读取现有 Alembic 配置 |
| `command.upgrade(config, "head")` | 应用目标库尚未执行的迁移，推进到最新版本 |
| `command.current(config)` | 查询目标库当前的迁移版本 |

这是通过 Python 调用 Alembic 的命令接口，迁移时仍会执行现有 `env.py`。
`print(..., flush=True)` 先把不含密码的目标库名输出到终端，再进入迁移。

把版本查询放在同一个进程里，是为了让它使用同一次临时连接配置。
这段代码退出后，再单独运行普通的 `uv run alembic current`，不会继承这里设置的测试库地址。

## 5. 执行后看什么

如果测试库仍是空库，成功执行后应能看到以下关键行，其他日志省略：

```text
迁移目标库： memory_v2_test
INFO  [alembic.runtime.migration] Running upgrade  -> 9dfa25c224fa, init core tables
9dfa25c224fa (head)
```

上面先列出预期关键行；本次实际执行与核查结果记录在下一节。
`Running upgrade` 表示开始执行对应迁移；命令无报错结束，再查到目标版本，才说明迁移已推进到这里。

本项目这份迁移应创建 5 张业务表，Alembic 另建 1 张版本记录表：

```text
books
users
bookshelf_entries
tags
entry_tags
alembic_version
```

### 为什么出现两组 Context impl 日志

这次依次调用了 `command.upgrade(config, "head")` 和 `command.current(config)`。
两次调用都会运行迁移环境 `env.py`，所以初始化上下文的日志各出现一次。

实际执行迁移的 `Running upgrade` 只有一条；第二组初始化日志后显示版本号，是查询当前版本的结果。

## 6. 本次执行与只读核查结果

2026-11-30，你执行后贴出的输出包含 `Running upgrade  -> 9dfa25c224fa` 和 `9dfa25c224fa (head)`。
随后独立读取 `TEST_DATABASE_URL`，在只读事务中查询实际库名、表、版本记录和约束，没有再次执行迁移。

| 核对项 | 实际结果 |
|---|---|
| 当前数据库 | `memory_v2_test` |
| 核查事务的只读状态 | `on` |
| `public` 下的表 | 5 张业务表 + `alembic_version` |
| 数据库记录的版本 | `9dfa25c224fa` |
| 本地迁移头 | `9dfa25c224fa` |
| 主键 / 唯一 / 检查 / 外键约束数量 | 6 / 4 / 8 / 5 |
| 5 张业务表的行数 | 均为 0 |

表集合、版本与约束数量符合这份首版迁移的预期，测试库的建表操作已核查通过。
这次设置只影响迁移进程，测试请求中的 `get_db` 仍需后续接到测试库。

2026-12-01 补讲模块首次导入的初始化过程后，已能正确判断：先导入 `app.db`，当时读到开发库地址，
随后再把环境变量改为测试库地址，已有 Engine 仍使用开发库的连接配置。

> **本小步已完成。** 迁移操作与只读核查通过，初始化顺序的场景判断已答对。
> 学习者要求继续，进入 [20：通过依赖替换让测试请求使用测试库](20-通过依赖替换让测试请求使用测试库.md)。

## 官方资料

- [Alembic：迁移环境、upgrade 与数据库版本记录](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [Alembic：通过 Config 调用 upgrade 与 current](https://alembic.sqlalchemy.org/en/latest/api/commands.html)
- [python-dotenv：默认不覆盖已有环境变量](https://bbc2.github.io/python-dotenv/)
- [Python 3.13：os.environ 与当前进程环境](https://docs.python.org/3.13/library/os.html#os.environ)
- [Python 3.13：模块首次导入时执行初始化语句](https://docs.python.org/3.13/tutorial/modules.html#more-on-modules)
- [SQLAlchemy 2.1：根据 URL 创建 Engine](https://docs.sqlalchemy.org/en/21/core/engines.html)
- [Python 3.13：从标准输入执行代码](https://docs.python.org/3.13/using/cmdline.html#interface-options)
- [zsh：Here document 多行输入](https://zsh.sourceforge.io/Doc/Release/Redirection.html)
