# Memory v2：生产级后端与 AI 演进载体

最近更新：2026-11-30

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
| [02：最小数据库连接与 `Base`](笔记/02-最小数据库连接与Base.md) | `.env` 读取、`engine` / `SessionLocal` 与最简 `Base` |
| [03：核心 ORM 模型（逐表初版）](笔记/03-核心ORM模型.md) | 从简到繁逐张表实现 5 张核心模型与 DDL 核对 |
| [04：Alembic 原理、初始化与首版迁移](笔记/04-Alembic原理与首版迁移.md) | 为何需要 Alembic、`env.py` 接线、审阅踩坑与升降级闭环 |
| [05：约束命名约定与确定性排序规则](笔记/05-约束命名约定与确定性排序规则.md) | `NAMING_CONVENTION` 模板占位符详解、`collation="C"` 与代码演进对照 |
| [06：`yield` 依赖生命周期与同步/异步边界](笔记/06-yield依赖生命周期与同步异步边界.md) | 生成器暂停恢复、`get_db` 每请求 Session 托管、`def` 线程池 vs `async def` 事件循环 |
| [07：注册接口与唯一约束冲突处理](笔记/07-注册接口与唯一约束冲突处理.md) | `from_attributes=True`、先踩坑再处理 `IntegrityError`（`23505` + `rollback`）与 422 脱敏 |
| [08：登录接口与 JWT 签发](笔记/08-登录接口与JWT签发.md) | 按 `username` 查库、密码哈希与假哈希校验、统一 `401` 响应头与签发短期 JWT |
| [09：当前用户依赖链、Bearer 认证与模块职责边界](笔记/09-当前用户依赖链与Bearer认证.md) | `HTTPBearer(auto_error=False)`、JWT 验签、`db.get()`、`GET /users/me` 与单向依赖金字塔 |
| [10：标签创建与列表查询](笔记/10-标签创建与列表查询.md) | `Field(validation_alias="id")` 字段映射、复合唯一 `(user_id, name)`、SQL 归属隔离与确定性排序 |
| [11：标签重命名与删除](笔记/11-标签重命名与删除.md) | `WHERE id AND user_id` 防 403 泄密、改同名幂等、SQLAlchemy 脏检查与 `204` 空响应 |
| [12：添加书架记录与 `ON CONFLICT` 共享书目](笔记/12-添加书架记录与ON_CONFLICT共享书目.md) | `rating` 严格整数、`@model_validator` 跨字段日期校验、`ON CONFLICT DO NOTHING` 与并发竞态原理 |
| [13：书架记录详情（`JOIN` 查询）与删除](笔记/13-书架详情JOIN查询与删除.md) | `select(BookshelfEntry, Book).join(...)`、纵深防御查关联标签与删除不伤共享书目 |
| [14：书架部分更新、`MISSING` 哨兵与 `updated_at` 边界](笔记/14-书架部分更新与MISSING哨兵.md) | `MISSING` 区分省略与显式 `null`、合并原值日期校验（数组 422）与 `updated_at` 仅变化时更新 |
| [15：书架记录与标签的多对多关联](笔记/15-书架记录与标签多对多关联.md) | 双归属校验防跨用户拼接、复合主键冲突转 `409`、3 种 `404` 区分与 `204` 空响应 |
| [16：书架列表分页、联合筛选、搜索与防 N+1 查询](笔记/16-书架列表分页筛选与防N+1查询.md) | 按“分页与 `total` → 筛选搜索 → 确定性排序 → N+1 与批量 `IN`”四轮推进，含 `contains(autoescape=True)` 字面搜索 |

## 目录入口

- [协作约定](AGENTS.md)
- [v2 接口与模型设计](DESIGN.md) · [共同接口契约](../API.md)
- [v1 内存版基线](../memory/README.md) · [演示前端](../../frontend/README.md)
