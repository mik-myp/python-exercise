# FastAPI · Memory 个人书架与阅读助手

最近更新：2026-11-23

Memory 是贯穿后端与 AI 应用阶段的学习载体。v1 与 v2 的账号、数据与凭证完全独立；实际进度见 [学习背景](../学习背景.md)，演进路线见 [学习路线](../学习路线.md)。

| 入口 | 用途 |
|---|---|
| [总体设计](DESIGN.md) | v1/v2 业务范围与演进定位 |
| [共同接口契约](backend/API.md) | 认证、响应与错误格式 |
| [v1 内存版](backend/memory/README.md) | FastAPI 分层工程基线、测试与学习笔记 |
| [v2 贯穿载体](backend/memory-sqlalchemy/README.md) | Stage 1～4 主实战工程（PostgreSQL + Alembic → LLM → RAG → Agent） |
| [演示前端](frontend/README.md) | AI 维护的 Mock 与真实接口联调界面 |

本地 `.env` 与密钥只保留在本机，绝不提交入库。
