# 跨阶段 TODO 清单

最近更新：2026-11-10（路线 2.0 落地：作废旧 M3～M7 相关条目，新增 S 系列条目，见 [ADR 0011](docs/adr/0011-route-replan-2.md)）

本文集中登记路线设计、知识全景和项目中**已明确后置、等待触发或等待学习者提供信息**的事项。`TODO(ID)` 是文档标记，不是学习完成状态；实际学习进度仍以[学习背景](学习背景.md)为准。

## 标记规则

- `状态：等待学习者`：需要用户后续提供选择或资源。
- `状态：阶段启动前必做`：进入指定阶段前必须先完成。
- `状态：条件触发`：只有出现指定问题时才展开。
- `状态：后置学习`：主线完成后再启动。
- 路线、知识全景或项目文档中如出现 `TODO(ID)`，必须能回到本文找到触发条件、当前状态和执行说明。
- `TODO(ID)` 表示待处理；完成后将本文对应状态改为 `已完成：YYYY-MM-DD`，并在原文位置改为 `DONE(ID)` 或删除内联标记，同时按项目约定更新[学习背景](学习背景.md)。
- `DONE(ID)` 只表示该后置事项已执行，不自动代表学习者已掌握相关内容。
- `TODO(MEMORY-MISTAKES-TRIM)`（条件触发）：S3 memory 重做时，或错题记录影响查阅时，按"仍有复习价值"整理 `fastapi-exercise/backend/memory/mistakes/` 与速查入口。
- 官方作答模板中的裸 `TODO` 是学习者待填写的题目占位符，不是本项目登记事项；不要改成 `TODO(ID)`，也不因本清单规则改写官方模板。

内联标记不要只删不记；如果该行已经没有后续作用，可以整行删除，但要在本文状态列留下 `已完成` 记录。

---

## 一、等待学习者提供

| TODO ID | 状态 | 触发条件 | 事项与执行说明 | 影响文档 |
|---|---|---|---|---|
| `TODO(MODEL-ENV)` | 等待学习者 | S5 模块 5.4（手写工具循环）启动前 | 学习者提供 `BASE_URL`、`API_KEY`、`MODEL`、embedding 模型等环境变量。文档只保留变量名，不保存真实值；收到后只写入本地受控 `.env`。 | [学习路线](学习路线.md) S5 |
| `TODO(VPS-DOMAIN)` | 等待学习者 | S8 启动前 | 学习者提供 VPS、域名和 DNS 控制信息。执行前确认服务器系统、访问方式、80/443 端口、DNS 解析和备份策略；真实地址与凭据不写入文档。 | [学习路线](学习路线.md) S8 |
| `TODO(ROOT-RENAME)` | 等待学习者 | 学习者决定重命名根目录时 | 重命名前检查本地脚本、IDE 配置、Git remote、绝对路径、文档链接和外部说明。 | [README](README.md) |
| `TODO(JAVA-DECISION)` | 等待学习者 | S9 完成后 | 重新决定 Java 定位：对照层 / 第二就业技能 / 放弃；依据当时市场、精力与兴趣。决定后重写 Java 路线（当前占位）。 | [学习路线](学习路线.md)（后置项）、[Java学习路线](Java学习路线.md) |

## 二、阶段启动前必做

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(RESOURCE-S5)` | 阶段启动前必做 | S5 启动前 1～2 周 | 按[学习资源候选](学习资源候选.md)的选资源流程调研 S5 主资料：当前 provider 的 Responses/Chat Completions 支持情况、结构化输出、工具调用文档、错误码、成本结构。 |
| `TODO(RESOURCE-S6)` | 阶段启动前必做 | S6 启动前 1～2 周 | 同上，调研 RAG 主资料：embedding 模型选型、pgvector 版本、LangChain splitter/vectorstore 对照对象。 |
| `TODO(RESOURCE-S7)` | 阶段启动前必做 | S7 启动前 1～2 周 | 同上，调研 LangGraph 版本与 checkpointer API。 |
| `TODO(RESOURCE-S8)` | 阶段启动前必做 | S8 启动前 1～2 周 | 同上，调研部署方案（VPS 基线、Nginx、进程管理、备份工具）。 |
| `TODO(EVALUATION-SET-S6)` | 阶段启动前必做 | S6 模块 6.4 前 | 定义 30～50 条评估集字段、阈值、越权与注入用例、报告格式（离线评估脚本口径，非测试框架）。 |
| `TODO(DESIGN-S9)` | 阶段启动前必做 | S9 选题评审前 | 准备选题评审材料：岗位 JD 匹配度分析、载体继续打磨 vs 换选题的成本对比。 |

## 三、已完成（保留记录）

| TODO ID | 完成日期 | 摘要 |
|---|---|---|
| `TODO(MEMORY-IDENTITY)` | 2026-11-04 | `users_dict` 按用户 UUID 建键；JWT `sub` 存用户 ID；已用一次性接口核对。S3 重做时以新实现为准。 |
| `TODO(SQL-REBUILD-W2-3)` | 2026-11-04 | Week 2～3 新版资料已重建（旧作答归档目录后按 ADR 0012 删除，历史由 Git 追溯）。完成状态只表示资料已准备。 |
| `TODO(API-SNAPSHOT-M2)` | 2026-11-02 | SQLAlchemy 2.1.6 环境核对。 |
| `TODO(SQLA-STAGE2-AUDIT)` | 2026-11-10 | 阶段2 基线重构为可从零重放；Alembic 移除（按 D8 待真实 schema 演进需求回归，S4 起项目第一天即用）。 |
| `TODO(SQL-WEEK4-6)` | 已作废 | Week 4～6 改为选学不排期（路线 2.0 S1）；触发点见路线 S1"内容与顺序"。 |

## 四、已作废（路线 2.0 取代）

以下条目随旧 M3～M7 路线作废（ADR 0011），不再执行；如未来需要，按新 S 阶段重新登记：

- `TODO(PROJECT-DESIGN-M3)`（ER 图与 API 契约设计 → 并入 S9 `TODO(DESIGN-S9)`）
- `TODO(API-SNAPSHOT-M3)`～`TODO(API-SNAPSHOT-M6)`（版本快照 → 并入各 `TODO(RESOURCE-S*)`）
- `TODO(WORKFLOW-STATE-DESIGN)`、`TODO(EVALUATION-SCHEMA)`（→ 并入 S7 / S6 启动前事项）
- 旧 `RAG-*`、`KNOWLEDGE-*`、`RESOURCE-*` 条目（资源池正文已删，见 `学习资源候选.md`）
