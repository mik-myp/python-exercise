# SQLAlchemy 学习与练习

最近更新：2026-11-23

本目录保存 SQLAlchemy 2.x 基础阶段的专题笔记与可运行脚本；实际进度见 [学习背景](../学习背景.md)，后续 FastAPI + PostgreSQL + Alembic 实战已并入 [学习路线](../学习路线.md#stage-1--生产级后端底座memory-v2) Stage 1（见 [memory-sqlalchemy](../fastapi-exercise/backend/memory-sqlalchemy/README.md)）。

| 模块 | 笔记入口 | 练习脚本 |
|---|---|---|
| 阶段 1 · Core/ORM 基础与双库 | [阶段 1 导读](阶段1/README.md)（8 篇） | [unit-1](unit-1/)（SQLite 为主，双库脚本支持本机 PostgreSQL） |
| 阶段 2 · 约束、事务、加载与索引 | [阶段 2 导读](阶段2/README.md)（8 篇） | [unit-2](unit-2/)（PostgreSQL + `run_exercise.py`） |

运行阶段 1 示例：

```bash
cd sqlalchemy-exercise/unit-1
uv run python 01_environment_and_sqlite.py
```

阶段 2 统一运行命令见 [阶段 2 导读](阶段2/README.md)。
