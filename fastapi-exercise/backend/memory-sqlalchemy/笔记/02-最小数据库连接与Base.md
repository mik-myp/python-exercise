# Memory v2 · 02：最小数据库连接与 `Base`

最近更新：2026-11-25

PostgreSQL 跑起来后，先不急着抽 `Settings` 类、工厂函数或命名规范。这一步只写 24 行极简 [app/db.py](../app/db.py)，把 Python 和 `memory_v2` 连通。

---

## 1. 初版实现（先跑通连库）

项目根目录准备本地 `.env`（已被 Git 忽略，模板见 [.env.example](../.env.example)）：

```dotenv
DATABASE_URL=postgresql+psycopg://memory_v2_app:memory_v2_dev_password@127.0.0.1:5433/memory_v2
```

在 `app/db.py` 里完成四件事：读环境变量 → 建引擎 → 建 Session 工厂 → 建 ORM 基类 `Base`。

> **演进提示**：下面保留的是初版最小连库写法。后续在 [第 05 篇](05-约束命名约定与确定性排序规则.md) 会给 `Base` 挂载统一命名约定，在 [第 23 篇](23-轻量路由拆分统一配置与CORS配置.md) 会把环境变量读取收敛到 `app/config.py`。

```python
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# 1. 按当前文件自身位置往上定位项目根目录的 .env（类似 Node.js 的 path.resolve(__dirname, '../.env')）
#    不写 load_dotenv(".env")：相对路径按终端 cwd 找，一旦换目录跑脚本或 pytest 就会静默读不到配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 2. 读取数据库连接串，缺失时启动期立刻抛错（快速失败，绝不静默回退到默认地址连错库）
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")

# 3. 创建全局数据库引擎（底层管理连接池，整个进程共享一份）：
#    - echo=True：开发期把 ORM 背后实际执行的 SQL 打印到终端，方便盯紧发了几条查询
#    - pool_pre_ping=True：每次借连接前先发一次轻量探活，防止 Docker 重启后拿到死连接直接炸 500
engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)

# 4. 创建 Session 工厂：以后每个 HTTP 请求从这里新建独立会话（工作区），绝不全局共用一个 Session
#    - autoflush=False：禁止 SELECT 前偷偷自动把内存里的半成品改动刷进库，避免意外时机触发约束报错
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """ORM 模型基类（初版先留空，所有模型类继承它以注册到同一份元数据）。"""

    pass
```

---

## 2. 几个关键写法为什么要这样写

### 2.1 为什么不用 `load_dotenv(".env")`？

相对路径 `".env"` 是按**终端当前目录（cwd）**找文件的。比如你退回仓库根目录执行 `uv run pytest`，cwd 变成了上级目录，相对路径就会静默失效。

用 `Path(__file__).resolve()`（等价于 Node.js 里基于 `__filename` 拼路径）沿着文件自身往上找，不管在哪个目录启动都能稳定命中：

```text
app/db.py ──► .parent (app/) ──► .parent (memory-sqlalchemy/) ──► / ".env"
```

### 2.2 为什么缺失 `DATABASE_URL` 要立刻抛异常？

配置缺失属于启动期硬错误。直接 `raise RuntimeError` 快速失败，远比静默回退到某个本地默认地址、结果偷偷连错库安全得多。

### 2.3 `engine` 与 `SessionLocal` 的分工和参数

- **`engine`**：掌管底层数据库连接池，整个进程共享一份（类似前端全局唯一的 `axios` 实例池）。
- **`SessionLocal`**：会话工厂，每个 HTTP 请求从它创建一个独立 `Session`，用完即关。

| 参数 | 作用 | 不开会怎样 |
|---|---|---|
| `echo=True` | 开发期在终端打印实际发出的 SQL | 看不清 ORM 背后发了几条 SQL，排查 N+1 抓瞎 |
| `pool_pre_ping=True` | 借出连接前先做一次轻量探活 | 重启 Docker 或空闲断连后，首个请求拿到死连接直接报错 |
| `autoflush=False` | 禁止 `SELECT` 前偷偷自动 `flush` | 半成品对象在意外时机被刷进库，提前触发数据库约束报错 |

---

## 3. 验证连通

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录运行：

```bash
uv run python -c '
from sqlalchemy import text
from app.db import SessionLocal

with SessionLocal() as db:
    print(db.execute(text("SELECT current_database(), 1")).one())
'
```

看到终端输出 `('memory_v2', 1)`，并伴随 `BEGIN`、`SELECT ...`、`ROLLBACK` 日志，说明已经稳稳连上开发库。

---

## 4. 30 秒速查 Q&A

### Q1：换个目录运行脚本时，为什么 `.env` 读不到了？

大概率是写了 `load_dotenv(".env")` 依赖终端 cwd；改用 `Path(__file__).resolve().parent.parent / ".env"` 就能固定锚定项目根目录。

### Q2：重启 Docker 容器后，接口第一次请求报数据库断连怎么防？

在 `create_engine(...)` 里开启 `pool_pre_ping=True`，连接池借出连接前会先探活，发现死连接会自动丢弃并重建。

### Q3：`engine` 和 `Session` 能不能都做成全局单例？

`engine` 应该全局共享（管连接池），但 `Session` 绝对不能全局共享——并发请求共用同一个 `Session` 会把彼此的事务和缓存数据彻底搅乱，必须通过 `SessionLocal()` 按请求隔离。

### Q4：为什么 `SessionLocal` 要显式关闭 `autoflush=False`？

默认 `autoflush=True` 会在你执行任意 `SELECT` 前，自动把当前 Session 里尚未提交的修改先 `flush` 到数据库，很容易在没准备好时提前撞上 `NOT NULL` 或唯一约束报错。
