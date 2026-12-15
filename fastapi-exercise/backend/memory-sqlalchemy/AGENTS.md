# Memory v2（Stage 1～4 主实战载体）协作约定

最近更新：2026-12-14

- 严格遵循 [根协作约定](../../../AGENTS.md) 中的**开工流程、带练 5 条硬门禁（零代写 / 先假数据再确认 / 严格单微步 / 分场景爬坡设计 + 清晰编码契约 + 自测前置 / 轻装守底线）、大 Step 结业检验与笔记规范**。
- 本目录是贯穿 [学习路线](../../../学习路线.md) Stage 1～4 的唯一主实战工程：已落地契约以 [DESIGN.md](DESIGN.md) 和 [API.md](../API.md) 为准，按需增量演进，绝不提前堆料或代写业务/工程代码文件。
- 基础设施与隔离底线：Docker Compose 运行 PostgreSQL 17（内置 `pgvector`），Alembic 管理双库（`memory_v2` / `memory_v2_test`）保数据增量迁移，`pytest` 严格运行在 `memory_v2_test` 的外层事务 + SAVEPOINT 隔离中，与 `../memory/`（v1）完全独立。
