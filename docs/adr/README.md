# 架构决策记录（ADR）

这里保存已经确定、且会影响后续多个阶段的取舍。每条决策一页，命名格式为 `NNNN-短标题.md`。

| 编号 | 决策 | 状态 | 日期 |
|---|---|---|---|
| [0001](0001-python-first-production-portfolio-before-java.md) | 先完成 Python 生产级求职作品，再启动 Java | 被 0002 取代 | 2026-10-28 |
| [0002](0002-route-replan-agent-personal-hub-java-pending.md) | 路线重规划：单 Agent 入主线、求职项目改为个人数据中枢 + 问答 Agent、Java 定位待定 | 并行纪律被 0003 修订，SQLAlchemy 结构被 0004 修订，其余有效 | 2026-10-30 |
| [0003](0003-sqlalchemy-parallel-with-sql-rebuild.md) | SQLAlchemy 与 SQL 重建并行，SQL 每日一个未完成单元 | 已采纳（术语随 0004 调整） | 2026-11-02 |
| [0004](0004-sqlalchemy-stages-and-video-first.md) | SQLAlchemy 改三阶段、视频/教程为主线、讲义先大纲随带写细化 | 已采纳 | 2026-11-03 |
| [0005](0005-doc-architecture-single-source.md) | 文档架构重组：单一事实源与最小文档集 | 已采纳 | 2026-11-03 |
| [0006](0006-sqlalchemy-handout-unit-level-detail.md) | SQLAlchemy 讲义单元级详写、带写与讲义同回合落定 | 已采纳 | 2026-11-03 |
| [0007](0007-sqlalchemy-split-mainline-core-orm.md) | SQLAlchemy 主线拆分：视频 M2-08 承担 Core 段，ORM 段以官方教程 + M2-09 为主线 | 已采纳 | 2026-11-03 |

## 什么时候写 ADR

- 选择会影响多个里程碑，且事后难以低成本推翻。
- 存在多个合理方案，需要留下"当时为什么没选另一个"。
- 决策有明确代价，未来可能因为条件变化而复审。

一次性实现细节、可随时改回的写法、纯个人偏好不写 ADR。术语口径见[术语表](../../GLOSSARY.md)，阶段安排见[学习路线](../../学习路线.md)。

## 模板

```text
# ADR NNNN：标题
- 状态：提议 / 已采纳 / 已废弃 / 被 NNNN 取代
- 日期：
- 相关文档：

## 背景
## 决策
## 后果（收益 / 代价）
## 触发复审的条件
```

状态变为"已废弃"或"被取代"时，不删除原文件，保留历史。
