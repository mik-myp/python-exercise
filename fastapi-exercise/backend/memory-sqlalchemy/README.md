# Memory v2：生产级后端与 AI 演进载体

最近更新：2026-11-24

本目录是贯穿 [学习路线](../../../学习路线.md) Stage 1～4 的唯一主实战工程。Stage 1 先按 [v2 设计](DESIGN.md) 与 [共同接口契约](../API.md) 完成 FastAPI + PostgreSQL + SQLAlchemy + Alembic + `pytest`，随后增量演进 `reading_notes`、LLM、RAG 与 Agent。

## 环境准备（Docker Compose + uv）

1. 启动 Docker Desktop，在本目录拉起 PostgreSQL 17（内置 `pgvector`，监听 `127.0.0.1:5433`，自动创建开发库 `memory_v2` 与测试库 `memory_v2_test`）：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
docker compose up -d
docker compose ps
```

2. 同步 Python 依赖并准备本地 `.env`（可参考 [.env.example](.env.example)，`.env` 已被 Git 忽略）：

```bash
uv sync
```

常用 Docker 命令：

- 查看数据库日志：`docker compose logs -f postgres`
- 停止容器（保留数据卷）：`docker compose stop`
- 停止并移除容器（数据卷仍在）：`docker compose down`
- 彻底清空数据库重来（会删除数据卷！）：`docker compose down -v`

## 学习笔记

| 笔记 | 主题 |
|---|---|
| [01：Docker 基础与 PostgreSQL 环境](笔记/01-Docker基础与PostgreSQL环境.md) | Image/Container/Volume/端口映射与常用命令 |
| [02：配置对象与数据库连接工厂](笔记/02-配置对象与数据库基座.md) | `@dataclass(frozen=True)`、`pool_pre_ping`、`autoflush` 与工厂函数 |
| [03：约束命名模板、`collation="C"` 与核心约束](笔记/03-约束命名、排序规则与核心约束.md) | `Base` 与 `NAMING_CONVENTION`、`collation="C"`、`char_length` 与多列唯一 |
| [04：`yield` 依赖与同步/异步边界](笔记/04-yield依赖与同步异步边界.md) | Session 生命周期、线程池 vs 事件循环、何时用 `async def` |

## 目录入口

- [协作约定](AGENTS.md)
- [v2 接口与模型设计](DESIGN.md) · [共同接口契约](../API.md)
- [v1 内存版基线](../memory/README.md) · [演示前端](../../frontend/README.md)
