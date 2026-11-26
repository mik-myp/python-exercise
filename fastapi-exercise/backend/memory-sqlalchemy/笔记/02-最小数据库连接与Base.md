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

```python
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# 按当前文件位置定位项目根目录的 .env，避免切换运行目录后读不到配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")

# 全局数据库引擎（管理连接池）；开启 SQL 日志与连接探活
engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)
# Session 工厂；每个请求从这里创建独立会话，关闭自动 flush
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """ORM 模型基类（初版先留空，后续挂载命名约定）。"""

    pass
```

---

## 2. 几个关键写法为什么要这样写

### 为什么不用 `load_dotenv(".env")`？

相对路径 `".env"` 是按**终端当前目录（cwd）**找文件的。一旦你退回仓库根目录跑脚本或 `pytest`，就会找不到 `.env`。

用 `__file__` 沿着文件自身往上找，不管从哪里运行命令都能精准命中：

```text
app/db.py ──► .parent (app/) ──► .parent (memory-sqlalchemy/) ──► / ".env"
```

### 为什么缺失 `DATABASE_URL` 要立刻抛异常？

配置缺失属于启动期硬错误。直接 `raise RuntimeError` 快速失败，远比静默回退到某个默认地址连错库安全得多。

### `engine` 与 `SessionLocal` 的分工和参数

- **`engine`**：掌管底层数据库连接池，整个进程共享一份。
- **`SessionLocal`**：会话工厂，之后每个 HTTP 请求从它创建一个独立 `Session`。

| 参数 | 作用 | 不开会怎样 |
|---|---|---|
| `echo=True` | 开发期在终端打印实际发出的 SQL | 看不清 ORM 背后发了几条 SQL |
| `pool_pre_ping=True` | 借出连接前先做一次轻量探活 | 重启 Docker 后拿到死连接直接报错 |
| `autoflush=False` | 禁止 `SELECT` 前偷偷自动 `flush` | 容易在意外时机触发写入或约束报错 |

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

## 4. 刻意留下的两处“留白”

这一步有两个地方是我们**有意先不做抽象**的：

- **直接导出全局 `engine` / `SessionLocal`**：目前只有一个开发库，最直观；等写 `pytest` 需要切到 `memory_v2_test` 时再重构。
- **`Base` 先写空壳 `pass`**：先用最朴素写法把 5 张表建完；等接入 Alembic 亲眼踩到“无名约束”的坑后，再回头给 `Base` 演进加上 `NAMING_CONVENTION`（见 [第 05 篇](05-约束命名约定与确定性排序规则.md)）。
