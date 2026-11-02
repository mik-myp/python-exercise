# sqlalchemy-exercise

SQLAlchemy 2.x 的学习与练习目录，对应[学习路线](学习路线.md)的 M2（SQLAlchemy 三卷）。

## 内容

| 文件/目录 | 用途 |
|---|---|
| [guide.md](guide.md) | 学习讲义（2026-11-02 已按 M2 三卷重写；入门使用 / 高级特性 / 搭配 FastAPI；入门卷 SQLite+PostgreSQL 双库，后两卷固定 PostgreSQL，无 MySQL；三卷均在 M2 前进条件验收范围内，卷2/卷3 为卷1 通过后的后置学习） |
| [学习过程.md](学习过程.md) | M2 详细学习过程（2026-11-02）：单元划分、每日节奏、资源对照、练习档位与三层验收 |
| `scripts/` | M2 动手脚本位置。按"边讲边带你写"约定，进入 M2 动手时逐节生成，当前为空 |

## 状态

| 项 | 状态 |
|---|---|
| 学习讲义 | **已重写（2026-11-02）**：按 M2 三卷（入门使用 / 高级特性 / 搭配 FastAPI）重写，全部代码片段以 SQLAlchemy 2.0.55 实测通过；待学习者复查 |
| M2 动手脚本 | 未开始（M2 尚未启动，见[学习背景](学习背景.md)） |

本目录只承载 SQLAlchemy 的学习与练习；FastAPI 集成迁移位置仍是 `fastapi-exercise/backend/memory-sqlalchemy/`。
