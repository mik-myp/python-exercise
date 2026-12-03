# Memory v2 · 19：为测试库应用现有 Alembic 迁移

最近更新：2026-12-03

上一步连上了 `memory_v2_test`，但它现在还是个空库，一张业务表都没有。

千万不要手写建表 SQL 去给测试库补表，那样很快就会和开发库漂移。正确的做法是：**把仓库里现有的同一套 Alembic 迁移脚本，原封不动地跑在测试库上**。

---

## 1. 为什么切换环境变量必须发生在导入 `app.db` 之前？

`alembic/env.py` 会导入 `app.db.DATABASE_URL`，而 `app/db.py` 在模块首次导入时，就会立刻读取 `os.getenv("DATABASE_URL")` 并创建全局 `engine`。

理解模块导入时机，能避开一个特别常见的测试坑：

```python
# ❌ 先导入 app.db 再改环境变量：engine 早已拿着开发库 URL 建好了，改环境变量毫无作用
from app.db import engine
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

# ✅ 在独立命令或任何 app.* 导入之前，就把进程里的 DATABASE_URL 指向测试库
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
from app.db import engine
```

`load_dotenv()` 默认 `override=False`——只要当前进程环境变量里**已经存在** `DATABASE_URL`，`load_dotenv()` 就不会用 `.env` 里的开发库地址覆盖它。

---

## 2. 不改 `.env`，单条命令把测试库升级到 `head`

借助上面这条优先级规则，只需要在单条终端命令里临时覆盖 `DATABASE_URL`，就能让 Alembic 对测试库执行迁移，完全不用去改本地 `.env`：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy

# 1. 把 .env 里的变量导入当前 shell（为了拿到 TEST_DATABASE_URL）
set -a && source .env && set +a

# 2. 只在本次命令进程里覆盖 DATABASE_URL，把测试库升级到最新迁移版本
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head

# 3. 核对测试库当前版本号
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic current
```

> **为什么不直接去改 `.env` 的 `DATABASE_URL`？** 改 `.env` 很容易忘改回来，下次启动 `uvicorn` 或再跑迁移时就会悄悄操作错库；临时进程变量只在这一条命令里生效，跑完即消失，零副作用。

---

## 3. 以后新增迁移时的同步习惯

只要修改了 `app/models.py` 并生成了新的 Alembic 迁移脚本（比如后面 Step 9 新增 `reading_notes` 表），开发库和测试库要保持同步升级：

```bash
# 升级开发库
uv run alembic upgrade head

# 同步升级测试库
set -a && source .env && set +a
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head
```

这样测试库跑出来的表结构、外键和 `CHECK` 约束，永远和开发库 100% 一致。
