# Python 与 AI 应用学习练习

最近更新：2026-11-17

这是 Python、后端、数据库与 AI 应用的个人学习仓库。**继续学习先打开[学习背景](学习背景.md)**，查看当前焦点、待检查项和对应文件；想了解整个阶段安排，从[学习路线](学习路线.md)开始。

## 文档入口

| 文档 | 职责 |
|---|---|
| [学习背景](学习背景.md) | 学习接续：当前进度、未决问题和个人偏好 |
| [学习路线](学习路线.md) | 阶段目标、主资料、前进条件及 L1～L4、①②验收定义 |
| [项目协作约定](AGENTS.md)和[通用规范](规范.md) | AI 开工入口，以及资料、练习检查和文档维护规则 |
| [知识全景](Python学习知识全景.md)与[术语表](GLOSSARY.md) | 查找概念之间的关系、对应笔记及项目统一用词 |
| [待办](TODO.md)与[架构决策](docs/adr/README.md) | 待办触发条件与已采纳的跨阶段取舍 |

[ADR 0015](docs/adr/0015-learning-docs-and-source-boundaries.md)记录现行文档分工；[ADR 0016](docs/adr/0016-progressive-and-reviewable-notes.md)记录笔记兼顾递进理解与复习回查的取舍。

## 学习与运行入口

| 子项目 | 入口 |
|---|---|
| [CS50 SQL](sql-exercise/cs50-sql/README.md) | 周次、官方课堂源码、复习笔记、官方练习和 AI 额外练习；各周说明列出需要下载或恢复的数据 |
| [SQLAlchemy](sqlalchemy-exercise/README.md) | 三阶段导读、问题模块讲义与脚本；各阶段说明使用 SQLite 或本机 PostgreSQL 的条件 |
| [Pydantic](pydantic-exercise/README.md) | 书架复习题、笔记与 `uv` 运行入口 |
| [FastAPI](fastapi-exercise/README.md) | Memory 内存版、数据库版、接口契约和[可独立运行的 Mock 前端](fastapi-exercise/frontend/README.md) |

整理文档后可在仓库根目录运行 `uv run --script scripts/check_docs.py`。工具范围见[文档维护](规范.md#文档链接与陈旧清理)。
