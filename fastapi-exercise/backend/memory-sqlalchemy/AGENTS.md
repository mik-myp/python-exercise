# Memory v2（Stage 1～4 主实战载体）协作约定

最近更新：2026-11-23

- 继承 [根协作约定](../../../AGENTS.md)。本目录是贯穿 Stage 1～4 的唯一主实战工程：首期接口以 [DESIGN.md](DESIGN.md) 和 [API.md](../API.md) 为准，随后按 [学习路线](../../../学习路线.md) 依次扩展 `reading_notes`、LLM、RAG 与 Agent。
- 核心模型、路由、服务逻辑、SQL/检索与 Agent 状态机由学习者主导实现；脚手架、Docker Compose、测试夹具、样板代码与审查由 AI 协助。
- 从 Stage 1 起使用 Alembic 管理结构变更，使用 `pytest` 验证核心路径、归属隔离与事务回滚。
- 与 `../memory/`（v1）完全独立，不混用数据库、配置或令牌。
