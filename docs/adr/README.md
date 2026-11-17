# 架构决策记录（ADR）

最近更新：2026-11-17

这里保存已经确定、且会影响后续多个阶段的取舍。每条决策一页，命名格式为 `NNNN-短标题.md`。

| 编号 | 决策 | 状态 | 日期 |
|---|---|---|---|
| [0001](0001-python-first-production-portfolio-before-java.md) | 先完成 Python 生产级求职作品，再启动 Java | 作品顺序被 0011 取代 | 2026-10-28 |
| [0002](0002-route-replan-agent-personal-hub-java-pending.md) | 路线重规划：单 Agent 入主线、求职项目改为个人数据中枢 + 问答 Agent、Java 定位待定 | 路线规划被 0011 取代；Java 待定与岗位目标保留 | 2026-10-30 |
| [0003](0003-sqlalchemy-parallel-with-sql-rebuild.md) | SQLAlchemy 与 SQL 重建并行，SQL 每日一个未完成单元 | SQL 顺序被 0009 修订，术语随 0004 调整，③层与 S1 结清点被 0013 修订 | 2026-11-02 |
| [0004](0004-sqlalchemy-stages-and-video-first.md) | SQLAlchemy 改三阶段、视频/教程为主线、讲义先大纲随带写细化 | 讲义生成方式与阶段3名称被 0008 修订，async 前置时点被 0013 修订 | 2026-11-03 |
| [0005](0005-doc-architecture-single-source.md) | 文档架构重组：单一事实源与最小文档集 | 验收定义由 0013 修订；文档分工由 0015 修订，单点维护不变 | 2026-11-03 |
| [0006](0006-sqlalchemy-handout-unit-level-detail.md) | SQLAlchemy 讲义单元级详写、带写与讲义同回合落定 | 被 0008 取代 | 2026-11-03 |
| [0007](0007-sqlalchemy-split-mainline-core-orm.md) | SQLAlchemy 主线拆分：视频 M2-08 承担 Core 段，ORM 段以官方教程 + M2-09 为主线 | 已采纳（固定单元映射被 0008 修订，后续演进见 0010） | 2026-11-03 |
| [0008](0008-sqlalchemy-handout-rebuild-by-stage.md) | SQLAlchemy 全量大纲与分阶段讲义重建 | 长文组织被 0010 取代，验收被 0013 修订，复习定位被 0016 修订 | 2026-11-03 |
| [0009](0009-sql-practice-order-and-doc-boundaries.md) | SQL 练习顺序补正与知识文档边界 | 决策3（归档保留）被 0012 取代，其余有效 | 2026-11-03 |
| [0010](0010-sqlalchemy-stage1-problem-modules.md) | SQLAlchemy 阶段1改为问题驱动模块 | 已采纳 | 2026-11-09 |
| [0011](0011-route-replan-2.md) | 学习路线整体重规划 2.0：S 系列取代 M 系列、求职项目不预设、学习期零测试、资源阶段前重选、AI 原生优先 | 部分被 0013 修订；S 系列、D1/D4～D6 与原生优先方向保留 | 2026-11-10 |
| [0012](0012-delete-not-archive.md) | 重构产物直接删除，不再归档 | 已采纳（取代 0009 决策3） | 2026-11-10 |
| [0013](0013-route-prerequisites-and-two-layer-acceptance.md) | 路线 2.1：两层验收、知识前置、AI 工程衔接与求职准备 | 书单前端时点部分被 0014 修订，其余有效 | 2026-11-13 |
| [0014](0014-memory-versions-and-ai-frontend.md) | Memory 书架分版本设计并由 AI 实现前端 | 已采纳 | 2026-11-16 |
| [0015](0015-learning-docs-and-source-boundaries.md) | 学习接续、笔记和资料来源分工 | 笔记审查由 0016 细化，其余有效 | 2026-11-17 |
| [0016](0016-progressive-and-reviewable-notes.md) | 同篇支持递进理解与复习回查 | 已采纳 | 2026-11-17 |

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
