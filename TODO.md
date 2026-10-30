# 跨阶段 TODO 清单

最近更新：2026-10-29

本文集中登记路线设计、知识全景和求职项目中**已明确后置、等待触发或等待学习者提供信息**的事项。`TODO(ID)` 是文档标记，不是学习完成状态；实际学习进度仍以[学习背景](学习背景.md)为准。

## 标记规则

- `状态：等待学习者`：需要用户后续提供选择或资源。
- `状态：阶段启动前必做`：进入指定里程碑前必须先完成。
- `状态：条件触发`：只有出现指定问题时才展开。
- `状态：后置学习`：主线完成后再启动。
- `状态：已登记`：事项已进入本清单，尚未执行。
- 路线、知识全景或项目文档中如出现 `TODO(ID)`，必须能回到本文找到触发条件、当前状态和执行说明。
- `TODO(ID)` 表示待处理；完成后将本文对应状态改为 `已完成：YYYY-MM-DD`，并在原文位置改为 `DONE(ID)` 或删除内联标记，同时按项目约定更新[学习背景](学习背景.md)。
- `DONE(ID)` 只表示该后置事项已执行，不自动代表学习者已掌握相关内容。

完成前后的写法对照（示例，用 `<ID>` 占位，不对应真实条目）：

```text
# 完成前，在路线文档中
> TODO(<ID>)：M4 通过、进入 M5 前，核对当前版本。

# 完成后：TODO.md 的状态列改为
| `DONE(<ID>)` | 已完成：2026-10-29 | … |

# 完成后：原位置的内联标记改为
> DONE(<ID>)：已于 2026-10-29 核对 SQLAlchemy 2.1 与驱动版本，结论见本阶段主资料。
```

内联标记不要只删不记；如果该行已经没有后续作用，可以整行删除，但要在本文状态列留下 `已完成` 记录。

---

## 一、等待学习者提供

| TODO ID | 状态 | 触发条件 | 事项与执行说明 | 影响文档 |
|---|---|---|---|---|
| `TODO(RESOURCE-SELECTION)` | 等待学习者 | 学习者明确提供资料选择结果 | 资料选择流程暂停。候选池已于 2026-10-29 按视频优先重新检索（129 条，含 M5 的 SQLAlchemy × FastAPI 专题）。后续收到选择后，把入选资料回填为对应阶段主资料，并移除或关闭本 TODO；未选择前不把候选资源当主资料。 | [学习资源候选](学习资源候选.md)、[学习资源精读地图](学习资源精读地图.md)、[学习路线](学习路线.md)、[Java学习路线](Java学习路线.md) |
| `TODO(MODEL-ENV)` | 等待学习者 | 进入 M7 前，或更早需要做真实模型连通性验证 | 学习者后续提供 `BASE_URL`、`API_KEY`、`MODEL`、向量模型等环境变量。文档只保留变量名，不保存真实值；收到后只写入本地受控 `.env` 或服务器密钥环境。 | [学习路线](学习路线.md) |
| `TODO(VPS-DOMAIN)` | 等待学习者 | 进入 M12 前 | 学习者后续提供 VPS、域名和 DNS 控制信息。执行前需确认服务器系统、访问方式、80/443 端口、DNS 解析和备份策略；真实地址与凭钥不写入文档。 | [学习路线](学习路线.md) |
| `TODO(ROOT-RENAME)` | 等待学习者 | 学习者决定把根目录 `python-exercise` 重命名为 `full-stack-ai` 时 | 重命名前检查本地脚本、IDE 配置、Git remote、绝对路径、文档链接和外部说明。默认只改根目录名，不在当前文档中提前改相对链接。 | [README](README.md)、路线与知识全景文档 |

---

## 二、知识全景后续扩展

| TODO ID | 状态 | 触发条件 | 事项与执行说明 | 影响文档 |
|---|---|---|---|---|
| `TODO(M1M2-BACKFILL)` | 条件触发 | 当前练习、M5～M13 项目或测试暴露 Python / FastAPI / Pydantic 具体薄弱点 | M1/M2 目前只做回补地图。出现具体问题时，把对应主题扩展为完整概念卡片，追加稳定 ID，不重排既有编号。 | [Python学习知识全景](Python学习知识全景.md) |
| `TODO(KNOWLEDGE-M9)` | 阶段启动前必做 | M8 可靠 RAG 基线通过，准备进入 M9 | 把 M9 从中粒度概念地图扩展为完整卡片；先登记评估失败样例类型，再决定清洗、切分、检索、生成、成本或时延优化。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(KNOWLEDGE-M10)` | 阶段启动前必做 | M9 增强层收束，准备进入 M10 | 扩展工单状态机、工具 proposal、审批、幂等、并发和审计卡片；同时补当前数据库版本的隔离与锁语义。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(KNOWLEDGE-M11)` | 阶段启动前必做 | M10 数据库状态机通过，准备进入 LangGraph | 扩展 StateGraph、Node、Edge、Checkpointer、thread_id、Interrupt/Resume 细节；先核对当前 LangGraph 版本和 PostgreSQL checkpointer API。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(KNOWLEDGE-M12)` | 阶段启动前必做 | 求职项目功能稳定，准备生产化 | 扩展生产部署、日志、观测、配额、备份恢复、CI、安全扫描和运行手册卡片；同时核对 Caddy、Docker Compose、PostgreSQL、OTel 当前文档。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(KNOWLEDGE-M13)` | 阶段启动前必做 | 生产部署基线完成，准备整理作品包 | 扩展 ADR、C4、数据模型说明、RAG 报告、演示脚本和面试解释的卡片与文档模板。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(KNOWLEDGE-M14)` | 后置学习 | M13 求职作品包完成 | 扩展 Transformer、attention、tokenizer、采样、量化、推理优化等理论卡片；不得阻塞求职项目或 Java 启动。 | [Python学习知识全景](Python学习知识全景.md)、[学习路线](学习路线.md) |
| `TODO(JAVA-KNOWLEDGE-J1)` | 阶段启动前必做 | Python M13 通过，准备启动 J1 | 把 J1 中粒度卡片扩展为超细卡片，并核对 Java LTS、Maven/Gradle、JUnit 当前版本。 | [Java学习知识全景](Java学习知识全景.md)、[Java学习路线](Java学习路线.md) |
| `TODO(JAVA-KNOWLEDGE-J2)` | 阶段启动前必做 | J1 通过，准备启动 J2 | 扩展 Spring Boot、REST、JPA、事务、Flyway、Security、测试卡片；核对 Spring Boot 当前稳定版、Java 支持范围和包名。 | [Java学习知识全景](Java学习知识全景.md)、[Java学习路线](Java学习路线.md) |
| `TODO(JAVA-KNOWLEDGE-J3)` | 阶段启动前必做 | J2 通过且 Python 求职服务仍可运行 | 扩展 Java 调 Python 的 OpenAPI 契约、RestClient、身份传递、trace、超时和降级卡片；Spring AI 仅做概念对照。 | [Java学习知识全景](Java学习知识全景.md)、[Java学习路线](Java学习路线.md) |

---

## 三、阶段启动前版本快照

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(API-SNAPSHOT-M5)` | 阶段启动前必做 | M4 通过，准备 M5 | 核对 SQLAlchemy 当前版本、2.x 教程入口、数据库驱动和 Alembic 版本；补最小语法骨架。 |
| `TODO(API-SNAPSHOT-M6)` | 阶段启动前必做 | M5 通过，准备建求职项目 | 核对 FastAPI、Pydantic、SQLAlchemy、Alembic、PostgreSQL、pgvector、pwdlib/PyJWT 当前版本和迁移说明。 |
| `TODO(API-SNAPSHOT-M7)` | 阶段启动前必做 | M6 基础通过，准备接模型 | 核对 provider 支持 Chat Completions 还是 Responses、structured outputs、tools、streaming、usage 字段和错误格式。 |
| `TODO(API-SNAPSHOT-M8)` | 阶段启动前必做 | M7 通过，准备 RAG | 核对 embedding 模型维度、上限、批量调用、pgvector 版本、距离函数和索引语法。 |
| `TODO(API-SNAPSHOT-M9-M14)` | 阶段启动前必做 | 每次进入 M9～M14 对应阶段 | 只为当前进入阶段补版本快照，不提前固化远期 API。 |
| `TODO(SPRING-VERSION-SNAPSHOT)` | 阶段启动前必做 | Java J1 或 J2 启动前 | 核对 Spring Boot、Spring Framework、Spring Data JPA、Spring Security、Java LTS、Maven/Gradle 当前稳定版本。 |

---

## 四、项目设计后置事项

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(PROJECT-DESIGN)` | 阶段启动前必做 | M5 通过，创建 `it-helpdesk-ai` 前 | 建立项目设计文档：字段级 ER 图、API 契约、工单状态机、评估集 schema、部署拓扑、审计事件设计。知识全景不承载项目规格。 |
| `TODO(EVALUATION-SCHEMA)` | 阶段启动前必做 | M8 建固定评估集前 | 定义 30～50 条评估集字段、阈值、安全零容忍用例和回归报告格式。 |
| `TODO(WORKFLOW-STATE-DESIGN)` | 阶段启动前必做 | M10 开始前 | 设计完整状态机、审批表、幂等键表、审计快照和状态迁移测试矩阵。 |
| `TODO(PRODUCTION-RUNBOOK)` | 阶段启动前必做 | M12 开始前 | 编写部署、回滚、备份恢复、密钥轮换、日志查询、模型故障处理手册。 |

---

## 五、技术条件触发事项

| TODO ID | 状态 | 触发条件 | 事项与执行说明 |
|---|---|---|---|
| `TODO(ASYNC-LOCAL)` | 条件触发 | 出现明确并发瓶颈、长请求阻塞或需局部异步优化 | 只在局部引入 async；不同步转全异步，不把 async 作为默认风格。 |
| `TODO(STREAMING-ENHANCE)` | 条件触发 | 非流式任务闭环稳定后，确有用户体验需求 | 先完成 SSE 小练习，再评估是否集成；不与审批、工具调用、工作流恢复同时叠加。 |
| `TODO(SQL-WEEK4-6)` | 条件触发 | M5 之后需要视图、索引、执行计划、事务隔离或方言扩展 | Week 4～6 目前只是选学入口，不是 ORM 前置；启动时再按 PostgreSQL 主线扩展。 |
| `TODO(RAG-DOCX-EXCEL-OCR)` | 条件触发 | 首版 Markdown/TXT/HTML/PDF 稳定且评估显示需要更多格式 | 扩展 DOCX、Excel、OCR 摄取；每种格式必须单独记录解析失败样例和回归结果。 |
| `TODO(RAG-HYBRID)` | 条件触发 | 评估显示向量检索漏掉错误码、型号、专有名词等精确词 | 引入 PostgreSQL FTS + vector 双路召回，用 RRF 融合并回归。 |
| `TODO(RAG-RERANK)` | 条件触发 | 召回命中但排序错误，且时延/成本可接受 | 引入 reranker，对比前后指标；不得默认加入。 |
| `TODO(RAG-CONTEXTUAL-CHUNK)` | 条件触发 | 评估显示片段脱离文档上下文导致误检 | 试验 contextual chunking；先做小样本，不重构全部摄取流程。 |
| `TODO(RAG-QUERY-REWRITE)` | 条件触发 | 用户问题口语化、多条件或指代不清导致检索失败 | 增加查询改写；改写结果必须进入评估报告。 |
| `TODO(RAG-COST-LATENCY)` | 条件触发 | 生产指标显示成本或时延不可接受 | 评估缓存、batch、top-k、上下文压缩；优化必须同时看质量指标。 |
| `TODO(VIRUS-SCAN)` | 条件触发 | 生产环境面向不可信用户或安全要求提高 | 引入病毒扫描并加入部署资源评估；当前上传安全基线先不包含病毒扫描。 |
| `TODO(PROD-ADVANCED)` | 后置学习 | M13 作品包完成后仍继续运营，且需要更高可用性 | 才考虑 staging/production 双环境、压测、高可用、告警值班、灾备体系；这些不是当前入门级作品前置。 |
| `TODO(SPRING-AI-CONCEPT)` | 后置学习 | J2 通过后进入 J3 | 仅做 Spring AI ChatClient、Tool、RAG 概念对照，不做第二 AI 作品。 |
