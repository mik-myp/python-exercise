# sqlalchemy-exercise

SQLAlchemy 2.x 的学习与练习目录，对应[学习路线](../学习路线.md)的 **M2（三阶段：会用 / 正确用 / 接 FastAPI 上生产）**。

## 内容

| 文件/目录 | 用途 |
|---|---|
| [学习过程.md](学习过程.md) | M2 导航大纲：三阶段、22 单元（阶段1 含 Core 段 + ORM 段）、脚本映射、状态；讲义正文在 guide.md |
| [guide.md](guide.md) | 随堂讲义：章节号与单元号 1:1，单元级详写（ADR 0006）；Core 段跟 M2-08 视频，ORM 段跟官方教程 + M2-09（ADR 0007） |
| `scripts/` | 动手脚本位置；学习者按“边讲边带写”逐步重建（当前环境与骨架重建中） |

## 状态

| 项 | 状态 |
|---|---|
| 路线结构 | 三阶段（会用 / 正确用 / 接 FastAPI 上生产），见 [ADR 0004](../docs/adr/0004-sqlalchemy-stages-and-video-first.md) |
| 主资料 | 视频/教程顺序主线 + 官方文档核对；候选见[学习资源候选](../学习资源候选.md) M2 段（默认 M2-08），待学习者选定 |
| 讲义 | 随堂补充，按单元级详写（ADR 0006）；guide 章节与大纲单元 1:1 对齐 |
| 动手脚本 | 从头开始（ADR 0006）：单元 1 讲义已详写，`00_engine.py` 待带写；后续逐单元推进 |

本目录只承载 SQLAlchemy 的学习与练习；FastAPI 集成迁移位置仍是 `fastapi-exercise/backend/memory-sqlalchemy/`。
