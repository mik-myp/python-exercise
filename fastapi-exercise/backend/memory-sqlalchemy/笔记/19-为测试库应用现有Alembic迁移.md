# Memory v2 · 19：为测试库应用现有 Alembic 迁移

最近更新：2026-12-01

独立连接已经确认能连到 `memory_v2_test`，但测试库里还没有任何表。这一步不重写建表脚本，而是复用 [首版迁移文件](../alembic/versions/9dfa25c224fa_init_core_tables.py)，把测试库升级到与开发库一致的表结构。

| 核心问题 | 解决思路 |
|---|---|
| 两个库需要完全一致的表和约束 | 复用同一份 Alembic 迁移文件，各库用各自的 `alembic_version` 表记进度 |
| `alembic/env.py` 默认读 `DATABASE_URL` | 在独立 Python 进程里，于首次导入应用前临时设置 `os.environ["DATABASE_URL"]` |
| 需要建新迁移吗？ | 不需要——模型没变，只需要执行 `upgrade head` |

---

## 1. 为什么直接跑 `alembic upgrade head` 不会切到测试库？

先看当时 [alembic/env.py](../alembic/env.py) 里决定连接目标的接线：

```python
from app.db import DATABASE_URL, Base

config.set_main_option("sqlalchemy.url", DATABASE_URL)
```

`alembic/env.py` 会直接覆盖 `alembic.ini` 里的 `sqlalchemy.url`，改用 `app.db.DATABASE_URL`。因此只改 `alembic.ini` 不会切库，直接运行 `uv run alembic upgrade head` 也不会因为 `.env` 里存在 `TEST_DATABASE_URL` 就自动改连测试库。

---

## 2. 模块首次导入时机：为什么必须“先改环境变量，再导入应用”？

Python 第一次 `import app.db` 时，就会立刻执行模块顶层的初始化语句：

```python
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)
```

这个初始化时机决定了切库顺序绝对不能写反：

```python
# ❌ 顺序反了：先导入 app.db，此时已经按开发库地址建好了 engine
from app.db import engine
os.environ["DATABASE_URL"] = test_raw_url  # 已经晚了！已有 engine 不会自动改连测试库

# ✅ 正确顺序：在首次导入任何 app.* 模块之前设置环境变量
os.environ["DATABASE_URL"] = test_raw_url
# 之后再由 Alembic 加载 env.py 并首次导入 app.db；
# load_dotenv() 默认不覆盖进程里已有变量，因此顶层代码首次执行时拿到的是测试库地址
```

> **核心铁律**：`os.environ["DATABASE_URL"] = ...` 只影响当前这个 Python 进程（不改 `.env`，也不影响终端或其他正在运行的服务），但**必须在应用模块首次被导入之前执行**。普通重复 `import` 不会重新执行顶层语句。

整个切库迁移的数据流如下：

```text
读取并校验 TEST_DATABASE_URL（确认是 PostgreSQL 的 memory_v2_test）
  ──► 设置当前进程的 os.environ["DATABASE_URL"]
  ──► 调用 Alembic command.upgrade(config, "head")
  ──► env.py 首次导入 app.db（load_dotenv 不覆盖进程已有变量）
  ──► Alembic 连上 memory_v2_test 执行迁移，写入 alembic_version
```

---

## 3. 在终端用独立进程执行测试库迁移

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录执行下面整段命令（不新增一次性脚本文件，也不修改 `.env`）：

```bash
uv run python - <<'PY'
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

# 1. 读取并校验测试库配置，绝不误迁移开发库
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

# 2. 在应用模块首次导入前，临时切换本进程的 DATABASE_URL
os.environ["DATABASE_URL"] = raw_url
print("迁移目标库：", test_url.database, flush=True)

# 3. 复用现有 Alembic 配置升级到 head，并在同一进程核对当前版本
config = Config("alembic.ini")
command.upgrade(config, "head")
command.current(config)
PY
```

### ① `uv run python - <<'PY' ... PY` 与 `Path.cwd()`

`-` 让 Python 从标准输入读取代码；`<<'PY'` 给结束标记加单引号，防止 shell 提前展开代码里的 `$` 符号，末尾的 `PY` 须顶格写。

因为代码不是从 `.py` 文件运行、没有 `__file__`，这里改用 `Path.cwd()` 取得当前工作目录来定位 `.env`。

### ② 为什么把 `command.current(config)` 放进同一进程？

临时设置的 `os.environ["DATABASE_URL"]` 随着这个 Python 进程退出就会消失。如果在外面单独执行 `uv run alembic current`，查到的仍然是开发库的版本，而不是测试库。

### ③ 为什么输出里会出现两组 `Context impl` 日志？

因为先后调用了 `command.upgrade(config, "head")` 和 `command.current(config)`，两次命令都会加载一次 `env.py`。实际建表的 `Running upgrade` 只会出现一条，第二组之后打印的版本号是 `current` 的查询结果。

---

## 4. 预期输出与核对清单

空测试库执行成功后，会看到关键输出：

```text
迁移目标库： memory_v2_test
INFO  [alembic.runtime.migration] Running upgrade  -> 9dfa25c224fa, init core tables
9dfa25c224fa (head)
```

迁移只会同步表结构与约束，不会复制开发库的任何业务数据。执行完后，测试库 `public` 下应具备以下结构：

| 核对项 | 预期结果 |
|---|---|
| 目标数据库 | `memory_v2_test` |
| `public` 下的表（6 张） | `users`、`books`、`bookshelf_entries`、`tags`、`entry_tags`、`alembic_version` |
| `alembic_version` 版本号 | 与本地最新迁移头一致（首版为 `9dfa25c224fa`） |
| 主键 / 唯一 / 检查 / 外键约束 | `6 / 4 / 8 / 5`（与开发库一致） |
| 5 张业务表行数 | 均为 `0` |

> **之后每次新增迁移，记得给测试库同步跑一遍。** 开发库升级后，测试库不会自动跟着建表，需要重新跑一次上面的命令让两库结构保持一致。

表结构就绪后，下一步就是把 FastAPI 请求里的 `Depends(get_db)` 正式替换到测试库。
