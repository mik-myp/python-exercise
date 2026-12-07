# 前端协作约定

最近更新：2026-12-07

本目录是 AI 维护的演示与联调前端，属于 [学习路线](../../学习路线.md) 的薄演示层，学习者无需手写前端。

- 严格遵守 [v1/v2 设计](../DESIGN.md) 与 [前端集成契约](INTEGRATION.md)，保持 `v1/v2 × mock/real` 四象限隔离；v1 重启清空状态不在前端补偿持久化。
- 已基于 Base UI 版 `shadcn/ui` + `Tailwind v4` + `Zustand` + `React Hook Form/Zod` + 原生 `fetch`/SSE 完成重构，覆盖 Stage 1 书架/标签/读书笔记与 Stage 2 上半场多轮聊天/调用账本；后续 Stage 2 Step 7～Stage 4 按需扩展 Tool Calling 卡片、RAG 来源引用与 Agent 审批界面（届时可评估接入 `@assistant-ui/react` 原语）。
- 改动后执行适用的类型检查与构建验证，未经明确要求不提交 Git。
