# Python 与 AI 应用学习练习

记录从 Python、FastAPI、Pydantic 和 SQL，到 API 优先的 AI 应用开发学习过程。 `TODO(ROOT-RENAME)`：后续把根目录 `python-exercise` 重命名为 `full-stack-ai` 前，先检查 Git、IDE、脚本和文档链接；见[TODO 清单](TODO.md)。当前已确认的进度见[学习背景](学习背景.md)，后续阶段见[学习路线](学习路线.md)。

## 学习入口

| 文档 | 用途 |
|---|---|
| [学习路线](学习路线.md) | 大块里程碑 + 卷的阶段安排、主资料、项目任务与前进条件（2026-10-30 重建，旧 M1～M14 作废） |
| [学习资源候选](学习资源候选.md) | 视频优先的候选池（129 条原始池）；按里程碑启动时筛选补充，不一次性重建 |
| [学习资源选择表](学习资源候选选择表.csv) | 129 条候选，可用表格工具勾选主线、备选、暂缓或跳过 |
| [学习资源精读地图](学习资源精读地图.md) | 各阶段推进顺序 + 里程碑启动核对清单（2026-10-30 按新路线重写） |
| [Python学习知识全景](Python学习知识全景.md) | Python 主线各阶段的概念卡片；按里程碑启动时重建，不一次性重写 |
| [Java学习知识全景](Java学习知识全景.md) | Java 定位待定，M7 完成前后决定后再处理 |
| [Java 学习路线](Java学习路线.md) | 待定占位：Java 定位（对照层 / 第二就业技能 / 放弃）在 Python M7 完成前后决定 |
| [TODO 清单](TODO.md) | 跨阶段待办、后续扩展、条件触发事项和等待学习者提供的信息 |
| [学习背景](学习背景.md) | 已确认的基础、当前进度、未决问题与学习偏好 |
| [术语表](GLOSSARY.md) | 路线、知识全景与 SQL 资料中反复出现的概念定义和易混说法 |
| [架构决策记录](docs/adr/README.md) | 影响多个阶段的已采纳决策及其代价和复审条件 |
| [实施计划与设计](docs/superpowers/README.md) | 已执行的练习重构与笔记整理计划，供追溯，不作为学习依据 |
| [资料整理规范](规范.md) | 笔记、图片、Psets 翻译与检查约定 |
| [项目协作约定](AGENTS.md) | AI 协助时需要遵守的规则 |

## 项目

| 目录 | 内容 |
|---|---|
| [fastapi-exercise](fastapi-exercise/) | 前后端个人书单项目；[memory](fastapi-exercise/backend/memory/README.md) 由学习者实现，[memory-plus](fastapi-exercise/backend/memory-plus/README.md) 为 AI 参考，[memory-sqlalchemy](fastapi-exercise/backend/memory-sqlalchemy/README.md) 为新路线 M2 ORM 化练习位置（当前为脚手架） |
| [pydantic-exercise](pydantic-exercise/README.md) | Pydantic 学习与练习 |
| [sql-exercise](sql-exercise/cs50-sql/README.md) | CS50 SQL 全周次资料入口：笔记、课堂源码、官方作业与持续练习 |
| [sqlalchemy-exercise](sqlalchemy-exercise/README.md) | SQLAlchemy 2.x 三卷讲义与动手脚本（按新路线重写，尚未开始） |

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

# M5 ORM 化练习位置（当前为脚手架）
cd fastapi-exercise/backend/memory-sqlalchemy
uv sync

# Pydantic 练习
cd pydantic-exercise
uv sync
uv run python exercise/01_basemodel.py

# 前端
cd fastapi-exercise/frontend
vp install
vp dev
```

各 SQL 周次的运行前提、数据重建和自测方式见对应周入口 `README.md` 中的 `practice/README.md` 或 `psets/README.md`。Week 6 的 MySQL、PostgreSQL 任务需要相应数据库环境，不能直接使用 SQLite 结果代替。
