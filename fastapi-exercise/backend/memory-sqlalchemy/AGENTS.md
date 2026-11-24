# Memory v2（Stage 1～4 主实战载体）协作约定

最近更新：2026-11-24

- 继承 [根协作约定](../../../AGENTS.md)。本目录是贯穿 Stage 1～4 的唯一主实战工程：首期接口以 [DESIGN.md](DESIGN.md) 和 [API.md](../API.md) 为准，随后按 [学习路线](../../../学习路线.md) 依次扩展 `reading_notes`、LLM、RAG 与 Agent。
- **从零到一由学习者亲手实现**：所有目录创建、配置文件、ORM 模型、Alembic 迁移、路由、服务逻辑与测试，均由学习者按操作流程亲手编写；AI 负责先摸底讲解原理、给出操作步骤、在 `笔记/` 同步沉淀去 AI 化笔记，以及审查与答疑（未经明确要求不代建或覆盖代码文件）。
- 从 Stage 1 起使用 Docker Compose 管理 PostgreSQL（内置 `pgvector`）、使用 Alembic 管理迁移、使用 `pytest` 验证核心路径、归属隔离与事务回滚。
- 与 `../memory/`（v1）完全独立，不混用数据库、配置或令牌。
