# 跨阶段 TODO 清单

最近更新：2026-11-13（路线 2.1：补齐模型、JD、部署、评估与容器化触发点，见 [ADR 0013](docs/adr/0013-route-prerequisites-and-two-layer-acceptance.md)）

本文集中登记路线设计、知识全景和项目中**已明确后置、等待触发或等待学习者提供信息**的事项。`TODO(ID)` 是文档标记，不是学习完成状态；实际学习进度仍以[学习背景](学习背景.md)为准。

## 标记规则

- `状态：等待学习者`：需要用户后续提供选择或资源。
- `状态：阶段启动前必做`：进入指定阶段前必须先完成。
- `状态：条件触发`：只有出现指定问题时才展开。
- `状态：后置学习`：主线完成后再启动。
- 路线、知识全景或项目文档中如出现 `TODO(ID)`，必须能回到本文找到触发条件、当前状态和执行说明。
- `TODO(ID)` 表示待处理；完成后将本文对应状态改为 `已完成：YYYY-MM-DD`，并在原文位置改为 `DONE(ID)` 或删除内联标记，同时按项目约定更新[学习背景](学习背景.md)。
- `DONE(ID)` 只表示该后置事项已执行，不自动代表学习者已掌握相关内容。
- `TODO(MEMORY-MISTAKES-TRIM)`（条件触发）：S3 memory 重做时，或错题记录影响查阅时，按“仍有复习价值”整理 `fastapi-exercise/backend/memory/mistakes/` 与速查入口。
- 官方作答模板中的裸 `TODO` 是学习者待填写的题目占位符，不是本项目登记事项；不要改成 `TODO(ID)`，也不因本清单规则改写官方模板。

内联标记不要只删不记；如果该行已经没有后续作用，可以整行删除，但要在本文状态列留下 `已完成` 记录。

---

## 一、等待学习者提供

| TODO ID | 状态 | 触发条件 | 事项与执行说明 | 影响文档 |
|---|---|---|---|---|
| `TODO(MODEL-ENV)` | 等待学习者 | S5 启动前 | 学习者提供 `BASE_URL`、`API_KEY`、`MODEL` 和 embedding 模型等环境变量。先核对聊天/embedding 是否由不同 provider 提供，以及推理、缓存、结构化输出、工具调用和计费支持；文档只保留变量名，不保存真实值，收到后只写入本地受控 `.env`。 | [学习路线](学习路线.md) S5 |
| `TODO(JD-CHECK)` | 等待学习者 | S5 启动前 | 学习者收集 20～30 条目标城市的真实 AI 应用开发岗位描述；AI 分析技能、深度和作品要求，校验 S5～S7，S9 选题时再抽样复核。不凭搜索摘要推断完整市场。 | [学习路线](学习路线.md) S5、S9 |
| `TODO(VPS-DOMAIN)` | 等待学习者 | S4c 启动前 | 学习者提供 VPS、域名和 DNS 控制信息。执行前确认服务器系统、访问方式、80/443 端口、DNS 解析和备份策略；若使用内地服务器，提前核对并启动 ICP 备案。真实地址与凭据不写入文档。 | [学习路线](学习路线.md) S4c |
| `TODO(ROOT-RENAME)` | 等待学习者 | 学习者决定重命名根目录时 | 重命名前检查本地脚本、IDE 配置、Git remote、绝对路径、文档链接和外部说明。 | [README](README.md) |
| `TODO(JAVA-DECISION)` | 等待学习者 | S9 完成后、进入 S10 时 | 重新决定 Java 定位：对照层 / 第二就业技能 / 放弃；依据当时市场、精力与兴趣。决定后重写 Java 路线（当前占位）。 | [学习路线](学习路线.md)（后置项）、[Java学习路线](Java学习路线.md) |

## 二、阶段启动前必做

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(SQL-W2-3-NATIVE-REVIEW)` | 阶段启动前必做 | 学习者继续 S1 Week 2 前 | 对照 SQLAlchemy 阶段1～2已练内容，逐题写出 Week 2～3 的原生 SQL 新增目标。官方题意不改；原创同构题可删减并同步编号、空白文件与导航，保留当前作答，不把 ORM 接触过当作 SQL 已通过。 |
| `TODO(RESOURCE-S4C)` | 阶段启动前必做 | S4c 启动前 1～2 周 | 调研直接部署主资料：Linux 进程管理、Nginx、HTTPS、DNS、PostgreSQL 备份恢复；资料先解释请求链路与故障原理，不先堆 Docker 命令。 |
| `TODO(RESOURCE-S5)` | 阶段启动前必做 | S5 启动前 1～2 周 | 调研当前 provider 的 Responses/Chat Completions、推理字段、缓存与价格、结构化输出、工具调用、错误码、同步 SSE、提示词版本和配额实现；先原生 API，后官方 SDK。 |
| `TODO(RESOURCE-S6)` | 阶段启动前必做 | S6 启动前 1～2 周 | 调研 embedding、pgvector 精确检索与 HNSW 过滤行为、长文档分块、忠于来源/拒答评估。LangChain 只作后段隔离对照，核对 `langchain-postgres` 与 pgvector 版本、自动建表和 Alembic `include_name` 边界。 |
| `TODO(RESOURCE-S7)` | 阶段启动前必做 | S7 启动前 1～2 周 | 调研两会话竞态、审批失败恢复、Agent 离线评估、MCP 协议与 Python SDK、LangGraph checkpointer/interrupt。框架对照使用隔离环境，核对 `PostgresSaver.setup()` 等自动建表与 Alembic 的边界。 |
| `TODO(RESOURCE-S8)` | 阶段启动前必做 | S8 启动前 1～2 周 | 调研 AI 服务部署加固：SSE 过 Nginx、pgvector/checkpoint 表迁移、密钥与配额、日志脱敏、告警和恢复演练。 |
| `TODO(EVALUATION-SET-S6)` | 阶段启动前必做 | S6 模块 6.4 前 | 定义 30～50 条有答案/无答案/越权/注入用例、阈值与报告格式。标准答案绑定源文档和必要事实，不绑定 chunk id；指标覆盖检索、引用、忠于来源、拒答、越权泄漏和注入攻击成功率。属于离线评估脚本，不是测试框架。 |
| `TODO(EVALUATION-SET-S7)` | 阶段启动前必做 | S7 模块 7.4 前 | 准备 15～20 个固定 Agent 任务，覆盖工具选择、是否审批、步数、成本、最终状态和副作用；同一集合用于手写版与 LangGraph 版对照。 |
| `TODO(DESIGN-S9)` | 阶段启动前必做 | S9 选题评审前 | 准备选题评审材料：复用并复核 `TODO(JD-CHECK)` 的岗位分析、载体继续打磨 vs 换选题的成本对比、评估与恢复口径。 |

## 三、条件触发

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(DEPLOY-CONTAINER)` | 条件触发 | S8 评估直接部署是否已无法满足环境复现或交付需求 | 学习者与 AI 明确采用或不采用 Docker 的理由。若采用，先学习镜像、容器、数据卷与网络原理，再改造部署；若不采用，记录结论，不把 Docker 当默认门槛。 |

## 四、已完成（保留记录）

| TODO ID | 完成日期 | 摘要 |
|---|---|---|
| `TODO(MEMORY-IDENTITY)` | 2026-11-04 | `users_dict` 按用户 UUID 建键；JWT `sub` 存用户 ID；已用一次性接口核对。S3 重做时以新实现为准。 |
| `TODO(SQL-REBUILD-W2-3)` | 2026-11-04 | Week 2～3 新版资料已重建（旧作答归档目录后按 ADR 0012 删除，历史由 Git 追溯）。完成状态只表示资料已准备。 |
| `TODO(API-SNAPSHOT-M2)` | 2026-11-02 | SQLAlchemy 2.1.6 环境核对。 |
| `TODO(SQLA-STAGE2-AUDIT)` | 2026-11-10 | 阶段2 基线重构为可从零重放；Alembic 移除（按当时 D8 待真实 schema 演进需求回归，现行 S4 组织方式见 ADR 0013）。 |
| `TODO(SQL-WEEK4-6)` | 已作废 | Week 4～6 默认选学不排期；S7 前的 Week 5 并发选段是例外，见路线 S1 与 S7。 |

## 五、已作废（路线 2.0 取代）

以下条目随旧 M3～M7 路线作废（ADR 0011），不再执行；如未来需要，按新 S 阶段重新登记：

- `TODO(PROJECT-DESIGN-M3)`（ER 图与 API 契约设计 → 并入 S9 `TODO(DESIGN-S9)`）
- `TODO(API-SNAPSHOT-M3)`～`TODO(API-SNAPSHOT-M6)`（版本快照 → 并入各 `TODO(RESOURCE-S*)`）
- `TODO(WORKFLOW-STATE-DESIGN)`、`TODO(EVALUATION-SCHEMA)`（→ 并入 S7 / S6 启动前事项）
- 旧 `RAG-*`、`KNOWLEDGE-*`、`RESOURCE-*` 条目（资源池正文已删，见 `学习资源候选.md`）
