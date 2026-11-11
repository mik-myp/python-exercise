# sqlalchemy-exercise

SQLAlchemy 2.x 的学习与练习目录，对应[学习路线](../学习路线.md)的 S2。

## 内容

| 文件/目录 | 用途 |
|---|---|
| [学习过程.md](学习过程.md) | 三阶段学习目录与流程导航 |
| [阶段1/](阶段1/README.md) | 会用 SQLAlchemy：8 个问题模块与旧单元映射 |
| [阶段2/](阶段2/README.md) | 正确使用 SQLAlchemy：8 个问题模块 |
| [阶段3.md](阶段3.md) | 接入 FastAPI 的生产基础：请求、事务与异常（8 个问题模块，练习在 memory-sqlalchemy） |
| [unit-1/](unit-1/) | 阶段1第一轮参考脚本与练习文件 |
| [unit-2/](unit-2/) | 阶段2 练习脚本与数据文件 |
| [阶段3.md](阶段3.md) | 接入 FastAPI 的生产基础：请求、事务与异常（8 个问题模块，练习在 [memory-sqlalchemy](../fastapi-exercise/backend/memory-sqlalchemy/README.md)） |

## 运行

```bash
cd sqlalchemy-exercise
cd unit-1
uv run python 01_environment_and_sqlite.py
```

每个阶段目录直接存放本阶段脚本与 SQLite 数据库文件。阶段1旧脚本暂不迁移，旧单元映射见[阶段1导读](阶段1/README.md)；阶段2旧单元映射见[阶段2导读](阶段2/README.md)。SQLite Engine 统一使用 `create_engine("sqlite:///unitNN.db")`；运行前先进入对应 `unit-N` 目录，让相对数据库文件自然落在本阶段内。

文档组织按 [ADR 0010](../docs/adr/0010-sqlalchemy-stage1-problem-modules.md)，实际进度见[学习背景](../学习背景.md)。讲义写作和带写方式见[规范](../规范.md)。

FastAPI 集成的练习位置为 `fastapi-exercise/backend/memory-sqlalchemy/`。
