# 跨阶段 TODO 清单

最近更新：2026-10-30

本文集中登记路线设计、知识全景和求职项目中**已明确后置、等待触发或等待学习者提供信息**的事项。`TODO(ID)` 是文档标记，不是学习完成状态；实际学习进度仍以[学习背景](学习背景.md)为准。

> 2026-10-30 起按新路线重建骨架（见 [ADR 0002](docs/adr/0002-route-replan-agent-personal-hub-java-pending.md)）：只登记新路线实际引用的 TODO；每个里程碑启动前为该阶段补充资源、TODO 与版本快照，不一次性重建全部旧条目。旧里程碑编号（M1～M14、J1～J3）已随旧路线作废。

## 标记规则

- `状态：等待学习者`：需要用户后续提供选择或资源。
- `状态：阶段启动前必做`：进入指定里程碑前必须先完成。
- `状态：条件触发`：只有出现指定问题时才展开。
- `状态：后置学习`：主线完成后再启动。
- `状态：已登记`：事项已进入本清单，尚未执行。
- 路线、知识全景或项目文档中如出现 `TODO(ID)`，必须能回到本文找到触发条件、当前状态和执行说明。
- `TODO(ID)` 表示待处理；完成后将本文对应状态改为 `已完成：YYYY-MM-DD`，并在原文位置改为 `DONE(ID)` 或删除内联标记，同时按项目约定更新[学习背景](学习背景.md)。
- `DONE(ID)` 只表示该后置事项已执行，不自动代表学习者已掌握相关内容。

内联标记不要只删不记；如果该行已经没有后续作用，可以整行删除，但要在本文状态列留下 `已完成` 记录。

---

## 一、等待学习者提供

| TODO ID | 状态 | 触发条件 | 事项与执行说明 | 影响文档 |
|---|---|---|---|---|
| `TODO(MODEL-ENV)` | 等待学习者 | 进入 M4 前，或更早需要做真实模型连通性验证 | 学习者后续提供 `BASE_URL`、`API_KEY`、`MODEL`、向量模型等环境变量。文档只保留变量名，不保存真实值；收到后只写入本地受控 `.env` 或服务器密钥环境。 | [学习路线](学习路线.md) |
| `TODO(VPS-DOMAIN)` | 等待学习者 | 进入 M7 前 | 学习者后续提供 VPS、域名和 DNS 控制信息。执行前需确认服务器系统、访问方式、80/443 端口、DNS 解析和备份策略；真实地址与凭据不写入文档。 | [学习路线](学习路线.md) |
| `TODO(ROOT-RENAME)` | 等待学习者 | 学习者决定把根目录 `python-exercise` 重命名时 | 重命名前检查本地脚本、IDE 配置、Git remote、绝对路径、文档链接和外部说明。默认只改根目录名，不在当前文档中提前改相对链接。 | [README](README.md)、路线文档 |
| `TODO(JAVA-DECISION)` | 等待学习者 | M7 求职作品包完成前后 | 重新决定 Java 定位：对照层 / 第二就业技能 / 放弃；依据当时市场、精力与兴趣。决定后依结果重写 Java 路线与知识全景。 | [学习路线](学习路线.md)、[Java学习路线](Java学习路线.md)、[Java学习知识全景](Java学习知识全景.md) |

---

## 二、阶段启动前版本快照与资料准备

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(API-SNAPSHOT-M2)` | 已完成：2026-11-02 | M1 通过，准备 M2 SQLAlchemy | 核对 SQLAlchemy 当前版本、教程入口、SQLite/PostgreSQL 驱动和 Alembic 版本；补三卷讲义所需最小语法骨架。**执行结果**：SQLAlchemy 2.0.55（PyPI 稳定线最新，官方 `latest` 文档已展示 2.1.6、PyPI 上 2.1 仅至 2.1.0b3 beta）、Alembic 1.20.1、psycopg 3.3.6、FastAPI 0.162.0、SQLite 驱动内置；教程入口 `docs.sqlalchemy.org/en/latest/tutorial/`；三卷讲义已按该版本重写并全部片段实测。 |
| `TODO(API-SNAPSHOT-M3)` | 阶段启动前必做 | M2 通过，准备建求职项目 | 核对 FastAPI、Pydantic、SQLAlchemy、Alembic、PostgreSQL、pwdlib/PyJWT 当前版本和迁移说明。 |
| `TODO(PROJECT-DESIGN-M3)` | 阶段启动前必做 | M2 通过，创建求职项目前 | 写字段级 ER 图（用户、书单、笔记、任务、消费、学习进度，全部 user_id 多用户就绪）、API 契约、认证与审计设计。 |
| `TODO(API-SNAPSHOT-M4)` | 阶段启动前必做 | M3 通过，准备接模型 | 核对 provider 支持 Chat Completions 还是 Responses、structured outputs、tools、streaming、usage 字段和错误格式。 |
| `TODO(API-SNAPSHOT-M5)` | 阶段启动前必做 | M4 通过，准备 RAG | 核对 embedding 模型维度、上限、批量调用、pgvector 版本、距离函数和索引语法。 |
| `TODO(EVALUATION-SCHEMA)` | 阶段启动前必做 | M5 建固定评估集前 | 定义 30～50 条评估集字段、阈值、安全零容忍用例和回归报告格式。 |
| `TODO(API-SNAPSHOT-M6)` | 阶段启动前必做 | M5 通过，准备 SQL 问答 Agent | 核对当前 LangGraph 版本和 PostgreSQL checkpointer API；表结构与数据字典喂给 Agent 的方案。 |
| `TODO(WORKFLOW-STATE-DESIGN)` | 阶段启动前必做 | M6 开始前 | 设计完整状态机、审批表、幂等键表、审计快照和状态迁移测试矩阵。 |
| `TODO(API-SNAPSHOT-M7)` | 阶段启动前必做 | M6 通过，准备生产上线 | 核对部署栈当前版本（Docker Compose、反向代理、CI 工具）。 |
| `TODO(PRODUCTION-RUNBOOK)` | 阶段启动前必做 | M7 卷1 开始前 | 编写部署、回滚、备份恢复、密钥轮换、日志查询、模型故障处理手册。 |

---

## 三、知识全景与资料按阶段重建

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(KNOWLEDGE-M1)` | 已登记 | 当前立即执行（M1 进行中） | 重建 M1 SQL 概念卡片：新里程碑编号映射（旧 M3+M4 内容合并），知识本身未变处只做编号调整；补 L1～L4 档位与三层验收标注。 |
| `TODO(KNOWLEDGE-M2)` | 阶段启动前必做 | M1 通过，准备 M2 | 重建 SQLAlchemy 三卷概念卡片，同步 `sqlalchemy-exercise/` 讲义重写。 |
| `TODO(KNOWLEDGE-M3)` | 阶段启动前必做 | M2 通过，准备 M3 | 重建求职项目基础概念卡片（FastAPI 应用结构、多用户 schema、认证权限、Alembic、测试）。 |
| `TODO(KNOWLEDGE-M4)` | 阶段启动前必做 | M3 通过，准备 M4 | 重建 AI 基础与模型调用概念卡片（token、上下文窗口、Embedding、结构化输出、工具调用、评估概念）。 |
| `TODO(KNOWLEDGE-M5)` | 阶段启动前必做 | M4 通过，准备 M5 | 重建可靠 RAG 概念卡片（摄取、pgvector、引用拒答、评估集、增强层）。 |
| `TODO(KNOWLEDGE-M6)` | 阶段启动前必做 | M5 通过，准备 M6 | 重建 SQL 问答 Agent、审批状态机、LangGraph 持久化概念卡片。 |
| `TODO(KNOWLEDGE-M7)` | 阶段启动前必做 | M6 通过，准备 M7 | 重建生产部署、日志、观测、配额、备份恢复、CI、安全扫描和运行手册卡片。 |
| `TODO(KNOWLEDGE-POST)` | 后置学习 | M7 作品包完成 | 按兴趣扩展多 Agent 编排与 LLM 理论（Transformer、attention、采样、量化、推理优化）卡片。 |
| `TODO(RESOURCE-M1)` | 阶段启动前必做 | M1 重建启动时 | 从候选池筛选 CS50 SQL 对应周次资源，补充新资源，回填为 M1 主资料。候选池已于 2026-10-30 按新路线全面复核增删（187 链接体检、视频全存活、版本基线一致）。 |
| `TODO(RESOURCE-M2)` | 阶段启动前必做 | M1 通过，准备 M2 | 从候选池筛选 SQLAlchemy 资源；外部资源不符合预期，以 AI 讲义为主资料。 |
| `TODO(RESOURCE-M3..M7)` | 阶段启动前必做 | 每次进入对应里程碑 | 为该阶段筛选补充资源并回填主资料，不提前固化远期资源。 |

---

## 四、技术条件触发事项

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(ASYNC-LOCAL)` | 条件触发 | 出现明确并发瓶颈、长请求阻塞或需局部异步优化 | 只在局部引入 async；不同步转全异步，不把 async 作为默认风格。 |
| `TODO(STREAMING-ENHANCE)` | 条件触发 | 非流式任务闭环稳定后，确有用户体验需求 | 先完成 SSE 小练习（M4 卷4 已含），再评估是否集成；不与审批、工具调用、工作流恢复同时叠加。 |
| `TODO(SQL-WEEK4-6)` | 条件触发 | 后续学习 Week 4～6 时 | Week 4～6 目前只是选学入口，不是 ORM 前置；启动时再按 PostgreSQL 主线扩展。**启动前先按视频 + 课堂源码对照官方笔记，对对应周的本地复习讲义做查漏补缺**（与 Week 0～3 于 2026-10-30 完成的核对同一流程）。 |
| `TODO(RAG-DOCX-EXCEL-OCR)` | 条件触发 | 首版 Markdown/TXT/HTML/PDF 稳定且评估显示需要更多格式 | 扩展 DOCX、Excel、OCR 摄取；每种格式必须单独记录解析失败样例和回归结果。 |
| `TODO(RAG-HYBRID)` | 条件触发 | 评估显示向量检索漏掉错误码、型号、专有名词等精确词 | 引入 PostgreSQL FTS + vector 双路召回，用 RRF 融合并回归。 |
| `TODO(RAG-RERANK)` | 条件触发 | 召回命中但排序错误，且时延/成本可接受 | 引入 reranker，对比前后指标；不得默认加入。 |
| `TODO(RAG-CONTEXTUAL-CHUNK)` | 条件触发 | 评估显示片段脱离文档上下文导致误检 | 试验 contextual chunking；先做小样本，不重构全部摄取流程。 |
| `TODO(RAG-QUERY-REWRITE)` | 条件触发 | 用户问题口语化、多条件或指代不清导致检索失败 | 增加查询改写；改写结果必须进入评估报告。 |
| `TODO(RAG-COST-LATENCY)` | 条件触发 | 生产指标显示成本或时延不可接受 | 评估缓存、batch、top-k、上下文压缩；优化必须同时看质量指标。 |
| `TODO(M6-FUSE)` | 条件触发 | M1+M2 完成后学习者自评 SQL 仍不稳 | 触发 M6 保险丝：SQL 引擎范围收缩为"只读、简单查询、RAG 为主"；作品包如实说明 SQL 引擎范围。 |
| `TODO(VIRUS-SCAN)` | 条件触发 | 生产环境面向不可信用户或安全要求提高 | 引入病毒扫描并加入部署资源评估；当前上传安全基线先不包含病毒扫描。 |
| `TODO(PROD-ADVANCED)` | 后置学习 | M7 作品包完成后仍继续运营，且需要更高可用性 | 才考虑 staging/production 双环境、压测、高可用、告警值班、灾备体系；这些不是当前入门级作品前置。 |
| `TODO(MULTI-AGENT-EXT)` | 后置学习 | M7 作品包完成后，学习者有兴趣 | 把单个问答 Agent 拆成"规划 → 查数据 → 验证 → 回答"多 Agent 协作小型模块；不进入主线里程碑。 |
| `TODO(OPEN-SOURCE-DECISION)` | 后置学习 | v1（M7）完成后 | 按当时意愿决定是否开源、是否追求用户量；若开源，以"导入自己的数据"为 v2 入口，启用 M3 已就绪的多用户与配额。 |
