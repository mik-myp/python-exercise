# sqlalchemy-exercise

SQLAlchemy 2.x 的学习与练习目录，对应[学习路线](../学习路线.md)的 M2。

## 内容

| 文件/目录 | 用途 |
|---|---|
| [学习过程.md](学习过程.md) | 三阶段完整学习大纲与单元导航 |
| [阶段1.md](阶段1.md) | 会用 SQLAlchemy：Core、ORM、Session、事务与双库练习 |
| [阶段2.md](阶段2.md) | 正确使用 SQLAlchemy：约束、迁移、事务与加载 |
| [阶段3.md](阶段3.md) | 接入 FastAPI 的生产基础：请求、异常与集成测试 |
| `scripts/` | 学习者随单元亲手实现的练习脚本；数据库文件是本地运行产物 |

文档组织按 [ADR 0008](../docs/adr/0008-sqlalchemy-handout-rebuild-by-stage.md)，实际进度见[学习背景](../学习背景.md)。讲义写作和带写方式见[规范](../规范.md)。

FastAPI 集成的练习位置为 `fastapi-exercise/backend/memory-sqlalchemy/`。
