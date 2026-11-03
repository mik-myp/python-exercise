# Python 与 AI 应用学习练习

记录从 Python、FastAPI、Pydantic 和 SQL，到 API 优先的 AI 应用开发学习过程。当前已确认的进度见[学习背景](学习背景.md)，后续阶段见[学习路线](学习路线.md)。`TODO(ROOT-RENAME)`：后续把根目录 `python-exercise` 重命名为 `full-stack-ai` 前，先检查 Git、IDE、脚本和文档链接；见[TODO 清单](TODO.md)。

## 文档入口

| 文档 | 唯一职责 |
|---|---|
| [学习路线](学习路线.md) | 里程碑/卷与阶段、项目任务、主资料、前进条件；L1～L4 阶梯与三层验收的唯一定义 |
| [学习背景](学习背景.md) | 当前进度、当前焦点、未决问题与学习偏好 |
| [资料整理与练习检查规范](规范.md) | 资料整理、练习检查、资源与知识全景维护、文档维护的操作规则 |
| [学习资源候选](学习资源候选.md) | 资源候选池与使用规则（版本基线、推进顺序、启动核对清单、选择标记） |
| [术语表](GLOSSARY.md) | 纯术语口径：概念定义与易混说法 |
| [Python学习知识全景](Python学习知识全景.md) | 概念卡片：M1 已建，其余里程碑启动前重建 |
| [Java 学习路线](Java学习路线.md) | Java 定位待定的占位文档；M7 完成前后决定后再处理 |
| [TODO 清单](TODO.md) | 跨阶段待办、条件触发事项与等待学习者提供的信息 |
| [架构决策记录](docs/adr/README.md) | 影响多个阶段的已采纳决策 |
| [实施计划与设计](docs/superpowers/README.md) | 已执行计划的历史记录，供追溯，不作为学习依据 |
| [项目协作约定](AGENTS.md) | AI 协助规则 |

文档架构原则：每类事实只在一个文档维护正文，其余文档只引用，见 [ADR 0005](docs/adr/0005-doc-architecture-single-source.md)。

## 项目

| 目录 | 内容 |
|---|---|
| [fastapi-exercise](fastapi-exercise/) | 前后端个人书单项目；[memory](fastapi-exercise/backend/memory/README.md) 由学习者实现，[memory-plus](fastapi-exercise/backend/memory-plus/README.md) 为 AI 参考，[memory-sqlalchemy](fastapi-exercise/backend/memory-sqlalchemy/README.md) 为 M2 阶段3 的 ORM 化练习位置（当前为脚手架） |
| [pydantic-exercise](pydantic-exercise/README.md) | Pydantic 学习与练习 |
| [sql-exercise](sql-exercise/cs50-sql/README.md) | CS50 SQL 全周次资料入口：笔记、课堂源码、官方作业与持续练习 |
| [sqlalchemy-exercise](sqlalchemy-exercise/README.md) | SQLAlchemy 2.x 三阶段讲义与动手脚本（大纲先行、边讲边带写细化） |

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

# M2 阶段3 ORM 化练习位置（当前为脚手架）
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
