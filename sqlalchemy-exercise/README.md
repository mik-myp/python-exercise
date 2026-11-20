# SQLAlchemy 学习与练习

最近更新：2026-11-19

本目录对应[学习路线](../学习路线.md)的 S2，使用 SQLAlchemy 2.x。各阶段的模块目录维护在各自的入口；实际进度见[学习背景](../学习背景.md)，讲义和带写方式见[本目录规范](规范.md)。

| 阶段 | 讲义入口 | 练习位置 |
|---|---|---|
| 阶段1 · 会用 SQLAlchemy | [阶段1导读](阶段1/README.md)：8 个问题模块及第一轮脚本映射 | [unit-1](unit-1/)：SQLite 为主，双库模块再接本机 PostgreSQL |
| 阶段2 · 正确使用 SQLAlchemy | [阶段2导读](阶段2/README.md)：8 个问题模块、本机 PostgreSQL 配置和运行命令 | [unit-2](unit-2/) |
| 阶段3 · 接入 FastAPI 的生产基础 | [阶段3导读](阶段3/README.md)：模块顺序与练习入口 | [memory-sqlalchemy](../fastapi-exercise/backend/memory-sqlalchemy/README.md)：数据库版 v2 |

从仓库根目录运行阶段1的首个参考脚本：

```bash
cd sqlalchemy-exercise/unit-1
uv run python 01_environment_and_sqlite.py
```

在 `unit-1/` 中运行 SQLite 脚本，相对路径的数据库文件会落在该目录。双库实验的连接与清理方式见[双库与综合应用](阶段1/08-双库与综合应用.md)；阶段2的练习以其导读的统一入口运行。
