# Python 学习与练习

记录从 Python、FastAPI、Pydantic 和 SQL，到全栈与 AI 应用开发的学习过程。当前已确认的进度见[学习背景](学习背景.md)，后续阶段见[学习路线](学习路线.md)。

## 学习入口

| 文档 | 用途 |
|---|---|
| [学习路线](学习路线.md) | 阶段安排、文档与视频、练习成果、进入下一阶段的依据 |
| [学习背景](学习背景.md) | 已确认的基础、进度、学习流程与协作偏好 |
| [资料整理规范](规范.md) | 笔记、图片、Psets 翻译与检查约定 |
| [项目协作约定](AGENTS.md) | AI 协助时需要遵守的规则 |

文档分工：

- 学习背景记录已经确认的进度、学习偏好和历史检查结果。
- 学习路线记录阶段目标、主资料、实践成果及进入下一阶段的条件。
- 规范记录笔记、Psets 与原创练习的具体整理和检查要求。
- 项目与周次 README 只负责导航、运行方式和资源入口。

## 项目

| 目录 | 内容 |
|---|---|
| [fastapi-exercise](fastapi-exercise/) | 前后端个人书单项目；[memory](fastapi-exercise/backend/memory/README.md) 由学习者实现，[memory-plus](fastapi-exercise/backend/memory-plus/README.md) 为 AI 参考 |
| [pydantic-exercise](pydantic-exercise/README.md) | Pydantic 学习与练习 |
| [sql-exercise](sql-exercise/cs50-sql/README.md) | CS50 SQL 全周次资料入口：笔记、课堂源码、官方作业与持续练习 |

## 环境与快速启动

当前项目主要使用：

| 工具 | 用途 |
|---|---|
| Python 3.13、`uv` | Python 示例、Pydantic 与 FastAPI 项目 |
| Node.js、pnpm、Vite+ | `fastapi-exercise/frontend` |
| `sqlite3` | CS50 SQL 的 SQLite 周次、练习与自测 |

常用入口：

```bash
# 学习者实现的内存版后端
cd fastapi-exercise/backend/memory
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000

# AI 参考实现
cd fastapi-exercise/backend/memory-plus
uv sync
uv run uvicorn app.main:app --reload

# Pydantic 练习
cd pydantic-exercise
uv sync
uv run python exercise/01_basemodel.py

# 前端
cd fastapi-exercise/frontend
vp install
vp dev
```

各 SQL 周次的运行前提、数据重建和自测方式见对应 `practice/README.md` 或 `psets/README.md`。Week 6 的 MySQL、PostgreSQL 任务需要相应数据库环境，不能直接使用 SQLite 结果代替。
