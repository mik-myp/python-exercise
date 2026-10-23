# Python 学习与练习

记录从 Python、FastAPI、Pydantic 和 SQL，到全栈与 AI 应用开发的学习过程。当前正在观看 CS50 SQL Week 2，实际进度见学习背景。

## 学习入口

| 文档 | 用途 |
|---|---|
| [学习路线](学习路线.md) | 阶段安排、文档与视频、练习成果、进入下一阶段的依据 |
| [学习背景](学习背景.md) | 已确认的基础、进度、学习流程与协作偏好 |
| [资料整理规范](规范.md) | 笔记、图片、Psets 翻译与检查约定 |
| [项目协作约定](AGENTS.md) | AI 协助时需要遵守的规则 |

当前路线：**SQL 设计与写入 → SQLAlchemy → FastAPI 数据库 → SQLModel 对照 → PostgreSQL、测试与部署 → LLM 应用 → RAG → Agent**。

## 项目与笔记

| 目录 | 内容 |
|---|---|
| [fastapi-exercise](fastapi-exercise/) | 前后端个人书单项目；[memory](fastapi-exercise/backend/memory/README.md) 由学习者实现，[memory-plus](fastapi-exercise/backend/memory-plus/README.md) 为 AI 参考 |
| [pydantic-exercise](pydantic-exercise/README.md) | Pydantic 学习与练习 |
| [sql-exercise](sql-exercise/cs50-sql/README.md) | CS50 SQL 全周次资料入口：笔记、课堂源码、官方作业与持续练习 |

| 周次 | 笔记 | 课堂源码 | 作业 |
|---|---|---|---|
| Week 0 · Querying | [笔记](sql-exercise/cs50-sql/week-0/notes/note.md) | [源码](sql-exercise/cs50-sql/week-0/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-0/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-0/practice/README.md) |
| Week 1 · Relating | [笔记](sql-exercise/cs50-sql/week-1/notes/note.md) | [源码](sql-exercise/cs50-sql/week-1/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-1/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-1/practice/README.md) |
| Week 2 · Designing | [笔记](sql-exercise/cs50-sql/week-2/notes/note.md) · [本周入口](sql-exercise/cs50-sql/week-2/README.md) | [源码](sql-exercise/cs50-sql/week-2/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-2/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-2/practice/README.md) |
| Week 3 · Writing | [笔记](sql-exercise/cs50-sql/week-3/notes/note.md) · [本周入口](sql-exercise/cs50-sql/week-3/README.md) | [源码](sql-exercise/cs50-sql/week-3/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-3/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-3/practice/README.md) |
| Week 4 · Viewing | [笔记](sql-exercise/cs50-sql/week-4/notes/note.md) · [本周入口](sql-exercise/cs50-sql/week-4/README.md) | [源码](sql-exercise/cs50-sql/week-4/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-4/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-4/practice/README.md) |
| Week 5 · Optimizing | [笔记](sql-exercise/cs50-sql/week-5/notes/note.md) · [本周入口](sql-exercise/cs50-sql/week-5/README.md) | [源码](sql-exercise/cs50-sql/week-5/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-5/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-5/practice/README.md) |
| Week 6 · Scaling | [笔记](sql-exercise/cs50-sql/week-6/notes/note.md) · [本周入口](sql-exercise/cs50-sql/week-6/README.md) | [源码](sql-exercise/cs50-sql/week-6/lecture-source/README.md) | [Psets](sql-exercise/cs50-sql/week-6/psets/README.md) · [持续练习](sql-exercise/cs50-sql/week-6/practice/README.md) |

每周按“视频 → 自行记录简易笔记 → AI 补充润色 → 复习 → 官方 Psets → 额外持续练习”学习。两类练习都逐套按“检查 → 自行修改 → 再检查”循环，当前套必做内容无正确性问题后，再进入下一套。SQLite 练习使用本地 `sqlite3`，其他方言按对应题目说明运行；检查结果直接在对话中反馈。后续周次的资料提前准备，不代表已经开始或完成，也不改变当前路线。
