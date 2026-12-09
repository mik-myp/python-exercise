# Memory v2 · 19：为测试库应用现有 Alembic 迁移

最近更新：2026-12-09

上一步连上了 `memory_v2_test`，但它现在还是个空库，一张业务表都没有。

千万不要手写建表 SQL 去给测试库补表，那样很快就会和开发库漂移。正确的做法是：**把仓库里现有的同一套 Alembic 迁移脚本，原封不动地跑在测试库上**。

---

## 1. 为什么切换环境变量必须发生在导入 `app.db` 之前？

和前端 ESM / CommonJS 模块一样，Python 模块里的顶层代码只在**首次 `import` 时执行一次**，执行完就会缓存结果。

`alembic/env.py` 会导入 `app.db.DATABASE_URL`，而 `app/db.py` 在首次导入的瞬间就会做完三件事：

```text
import app.db
  ──▶ 1. 执行 load_dotenv()（默认 override=False，不覆盖进程里已有的变量）
  ──▶ 2. 读取 DATABASE_URL = os.getenv("DATABASE_URL")
  ──▶ 3. 立刻执行 engine = create_engine(DATABASE_URL) 并缓存在模块里
```

如果顺序反了，后面再改 `os.environ` 根本来不及：

```python
# ❌ 先导入 app.db 再改环境变量：
#    第 1 行执行完时，engine 早已拿着开发库 URL 建好了，第 2 行改环境变量对已创建的 engine 毫无作用
from app.db import engine
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

# ✅ 在独立命令或任何 app.* 导入之前，就把当前进程的 DATABASE_URL 指向测试库：
#    后续 app.db 里执行 load_dotenv() 时，因为默认 override=False，不会用 .env 里的开发库地址覆盖它
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
from app.db import engine
```

> **核心规律**：`load_dotenv()` 默认 `override=False`——进程环境变量的优先级高于 `.env` 文件。只要启动命令前把 `DATABASE_URL` 设成测试库，`.env` 就不会把它盖回去。

---

## 2. 不改 `.env`，单条命令把测试库升级到 `head`

借助上面这条优先级规则，只需要在单条终端命令里临时覆盖 `DATABASE_URL`，就能让 Alembic 对测试库执行迁移，完全不用去改本地 `.env`：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy

# 1. 把 .env 里的变量临时导入并 export 到当前 shell（为了拿到 $TEST_DATABASE_URL）
#    set -a 表示“后面加载的变量自动 export 给子进程”，加载完立刻 set +a 恢复默认
set -a && source .env && set +a

# 2. 只在本次命令进程里把 DATABASE_URL 覆写成测试库，把测试库升级到最新迁移版本
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head

# 3. 核对测试库当前版本号（应与开发库的 alembic current 完全一致）
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic current
```

> **为什么不直接去改 `.env` 的 `DATABASE_URL`？** 改 `.env` 很容易忘改回来，下次启动 `uvicorn` 或再跑迁移时就会悄悄操作错库；临时进程变量只在这一条命令里生效，跑完即消失，零副作用。

---

## 3. 以后新增迁移时的同步习惯

只要修改了 `app/models.py` 并生成了新的 Alembic 迁移脚本，开发库和测试库要保持同步升级：

```bash
# 1. 升级开发库（默认读 .env 中的 DATABASE_URL）
uv run alembic upgrade head

# 2. 同步升级测试库（临时覆写进程环境变量）
set -a && source .env && set +a
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head
```

这样测试库跑出来的表结构、外键和 `CHECK` 约束，永远和开发库 100% 一致。

---

## 4. 30 秒速查 Q&A

### Q1：为什么 `DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head` 不会又被 `.env` 覆盖回开发库？

因为 `python-dotenv` 的 `load_dotenv()` 默认 `override=False`，遇到进程里已经存在的 `DATABASE_URL` 会主动跳过。

### Q2：命令里的 `set -a && source .env && set +a` 可以只写 `source .env` 吗？

只写 `source .env` 时，变量虽然进了当前 shell（所以 `DATABASE_URL="$TEST_DATABASE_URL"` 展开时能取到值），但其他变量不会自动 `export` 给子进程；加上 `set -a / set +a` 更稳妥，写脚本和日常排查都通用。

### Q3：如果测试库漏跑了新迁移，后面跑 `pytest` 会怎样？

测试表结构会和 ORM 模型脱节（比如缺表或缺字段直接报 SQL 错）；后面会在 `conftest.py` 里加上迁移版本号核对，漏迁时直接提前报错拦截。
