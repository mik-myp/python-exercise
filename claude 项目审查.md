# 项目审查

最近更新：2026-11-13（按学习者最新四项要求重新推导，并记录第一轮决策）

**结论：不再以“旧骨架合理、不需要推倒重来”为前提。** 学习者允许重新推导；全项目取消③层，只保留①②；所有资料必须严格贴合读者当前知识面貌并循序渐进；每个主题先理解原理，再学习框架封装。旧路线、既有进度和已准备资料都不能成为保留错误顺序的理由。

本次只修订审查结论，不表示路线、规范、ADR、学习进度或讲义已经同步修改。以下“建议”仍需按项目文档职责和 ADR 机制落地。

## 修订后的统一审查基准

- **验收只有①②**：①结果正确，核对正常、错误和必要边界路径；②解释到位，能在已学范围内说明输出单元、方法选择、关键数据或状态变化及其原因。不得再以任何名称设置③层、间隔重做门槛或变相的前进条件。
- **②不能只考复述 API**：涉及原理的模块，应解释封装背后发生了什么；但也不能拿尚未讲授的底层概念考学习者。
- **严格按当前知识面貌组织**：每个单元先列“已具备的前置、本单元新授、后续才学”。示例、练习和验收只能使用前两类；缺前置就先补，不用“照着运行”“后面再学”跳过。
- **原理先于框架**：先建立问题、机制、数据或状态变化和最小手写实现，再引入框架；框架对照用于理解封装与取舍，不能取代原理学习，也不能反过来污染已验收的原生实现。
- **允许重排和重建**：发现前置缺失时，优先修正依赖顺序，而不是维护沉没成本。已经发生的①②记录不自动证明满足新增的“原理解释”要求，应针对缺口补查；这不等于恢复③层。

## 一、会让验收失真或导致返工的问题

1. **旧验收机制与新要求冲突，①②也没有统一覆盖原理理解。**
   - 原审查把“③层从未执行”列为首要问题，建议进入下一阶段前结清；这与“全项目只保留①②”直接冲突，应删除，不再补排或补记③层。
   - 当天跑通并复述并不必然失真，真正要核对的是①是否有可复现证据，②是否覆盖本单元已讲的原理、结果粒度和选法理由。不能再用“间隔后仍会”替代②。
   - 路线、规范、术语表、学习背景、知识全景、项目协作约定及已准备练习中的三层口径要一起清理；ADR 0011 的旧验收条款由新 ADR 取代，不直接改写历史结论。S3/S9 原来的“只①②层”例外也随之失效，全路线统一①②。
   - 原③层中仍有阶段目标价值的任务，如不查资料手写工具循环、新语料搭管线、新工具接入和干净机器复现，不能机械删除或全塞给②。属于本阶段目标的，改为当次综合任务：独立实现与运行证据归①，解释归②；不再间隔重做，也不另称③。
   - `规范.md` 目前仍允许把尚未学习的建表、写入或回滚语句作为读者脚手架，这与新要求冲突。应改由 AI 在后台准备数据库，或提供静态输入/结果；不能让读者执行尚未理解的语句。
   - S3 的“空白重写”是阶段学习任务，不是③层；其他新情境综合练习也只按①②验收。

2. **S1 与 S2 的实际顺序破坏了循序渐进，不只是 SQL 进度停滞。**
   - SQL Week 2～3 的建模、约束和增删改尚未学习，SQLAlchemy 却已覆盖对应 ORM 映射、约束失败、事务、索引和方言内容；知识全景还用虚线弱化了这条依赖。
   - 仅在 S4 前给 S1 增加“截止点”不能修复原理倒置。应按模块重建依赖：原生 SQL 的结果粒度、关系、约束、写入和事务原理，先于依赖它们的 ORM 封装；索引、并发等也先建立数据库概念，再观察 ORM 如何生成 SQL。
   - 学习者已确认采用“先补前置，按需重学”：逐模块检查，能靠补原生原理和②解释解决的保留，有实质顺序或理解问题的模块再重学；不因已有进度继续沿用错误顺序。Week 2～3 在 SQLAlchemy 阶段3前完成。
   - Week 2～3 的题量仍应按“每题有新增目标”重审，但不能为赶进度删掉构成后续前置的内容。
   - SQLAlchemy 阶段1还存在“一次接触 Engine、URL、方言、驱动、连接池、懒初始化，先跑通即可”的安排。应按当前问题拆出最小必要概念，非必要概念后置，不能用后续反复出现代替首次解释。

3. **FastAPI 接入所需的前置概念排晚，同步/异步基线也需重新评估。**
   - “def 与 async def 的线程池差异、同步 ORM 为何能工作”放在 S5.5，但第一次需要它是 SQLAlchemy 阶段3；`memory` 现有路由又全是 `async def`，若在其中直接使用同步 Session，会阻塞事件循环。
   - 学习者已确认重新评估异步主线，因此不再预设“主线路由和数据库依赖统一用 `def`”。评估必须比较同步 `def` 方案与完整 async ORM 方案的前置知识、执行模型、复杂度和学习成本，再决定是否修改 D7；这不是已经决定切换异步。
   - 每请求 Session 依赖使用 `yield`，而学习者生成器基础薄弱，现有 `Annotated + Depends` 用法也不能替代依赖注入原理。顺序应是“迭代器/生成器与上下文清理 → Depends 如何解析、缓存及依赖作用域 → FastAPI `yield` 依赖 → 请求级 Session 生命周期”，不能直接给模板照抄。
   - 异步 SQLModel 视频和异步 JWT 示例不能作为默认主线教材；只有选定异步路线并补齐前置后，才能使用相应异步示例。

4. **S5 的 fake/real 边界自相矛盾，也可能用假模型替代真实原理。**
   - 5.0 的真实 usage 与成本、5.1 的 provider 能力核对、5.3 的真实结构化输出收敛，都不能由 fake model 证明。
   - `TODO(MODEL-ENV)` 应提前到 5.0 之前。先从真实 HTTP 请求、响应和消息结构学习；fake 仅限 5.2 的错误注入练习，可控制造 429、503、超时等失败，其固定输出不能验证真实 provider 行为或 5.3 的收敛性。
   - fake 的输入、固定输出和由谁提供必须写清，不能要求学习者先懂测试框架才能使用。聊天模型与 embedding 模型配置分开核对，不能假设同一家 provider 一定同时提供两者。

5. **并发控制全路线缺席，但 S7.2 的幂等依赖它。**
   - “重复批准不重复执行”必须覆盖两个请求同时读到 pending 的竞态；顺序点击两次不能证明幂等。
   - 在 ORM 或 LangGraph 封装之前，先用原生 PostgreSQL 的 `psql` 或 DB-API 两连接观察竞态、等待、提交和隔离行为，再学习带 `status='pending'` 条件的 UPDATE 与 `rowcount` 判断。
   - ②应覆盖 Read Committed 下 UPDATE 的等待与重判、`rowcount=0` 的含义。S2 模块7讲过“同步等待”不等于已经学过数据库竞态和隔离，两处不能互相替代。
   - CS50 Week 5 的相关内容可作为这个前置单元的资料来源，不必把整周改为必学；但不能继续保持“并发原理完全选学、框架功能却必须验收”的倒置。

6. **S4b 从 Alembic 工具出发，缺少迁移原理与工具边界。**
   - 顺序应改为“手工 SQL 改结构与保留数据 → 迁移版本、upgrade/downgrade 和基线 → Alembic 执行 → autogenerate 及盲区”，不能第一天只学自动生成命令。
   - 约束命名约定属于约束知识，应在首次设计项目约束时讲解；当前已在阶段2模块02错过该时点，需在补救中补齐，不能拖到 S4b 才记成 Alembic 命令。另讲清匿名约束、CHECK 与表达式变化、重命名等 autogenerate 盲区，并安排一次人工审阅和修改迁移脚本。
   - 阶段3的 `create_all` 数据库如何通过基线迁移与 `stamp` 接入 Alembic，必须在操作时先解释，再执行。
   - 验收只保留①②：迁移结果与回退结果正确，能解释迁移机制、版本状态和人工干预理由。

7. **S6 的检索顺序与评估设计会让结论不可信。**
   - 先学向量距离、精确扫描和权限过滤，再把 HNSW 作为近似索引对照；不能带着强制 `user_id` 过滤直接使用 HNSW，再把少返回误认为检索质量。
   - 评估不能只测检索。还要包含无答案问题、拒答是否正确、答案是否忠于引用，以及越权和间接注入用例。
   - “注入不生效”不是可保证的绝对达标线，应报告攻击成功率与具体失败样例；硬边界是越权零泄漏、未审批写操作不能执行。
   - 标准答案不要绑定易随分块参数变化的 chunk id，应指向来源与证据语义。语料要包含真正能触发分块的长文档；仓库 Markdown 可作为候选，也可聚合学习者自己导出的笔记与任务数据，但都要先确认内容适合作为评估语料。

## 二、内容缺口

8. **AI 能力到 Web 接口的递进路径缺失。** 应先确认公网服务边界，再按已有前置逐层接入，而不是到 S8 一次性补齐：
   - 原生 API 调用与消息原理之后，先接普通请求/响应接口；若确认主线需要流式对话，则在生成器与 SSE 原理之后接入流式接口。
   - 若产品需要连续会话，则在 Session、事务和模型分层之后增加会话与消息持久化。
   - 用户身份与权限之后，再增加按用户配额或限流；真实 Key 的公网服务不能缺少这一层。
   - 从 5.0 的 usage 记账逐步沉淀 LLM 调用日志，记录成本、错误与关联请求，同时明确敏感内容不入日志。

9. **Agent 没有评估。** 在学习者已经理解工具循环、审批和成本后，沿用固定输入的离线评估脚本：15～20 个任务核对工具选择、是否触发审批、终止、步数和成本。评估脚本不引入测试框架，也不额外设置③层。

10. **审批状态机缺失败与恢复语义。** 必须先手写定义 approved 后执行崩溃、执行失败、重启恢复和重复回调的行为，再学习 LangGraph checkpoint/interrupt。状态模型需要能区分“批准决定”和“执行结果”，必要时引入 executing/failed；不能指望框架自动补齐业务语义。

11. **provider 特性需要排在通用原理之后单独核对。** 通用消息与工具循环先讲清，再按实际选择的 provider 补充推理模型的 `reasoning_content` 回传、参数限制、缓存命中/未命中计费等差异。记账表分列缓存费用；不要把某一家 DeepSeek 行为写成所有模型的通用原理。

12. **MCP 不能仅因 SDK 示例短就升为提前实操。** 当前先保留认知性了解；它依赖的 JSON-RPC、stdio、子进程及 tool/resource/prompt 原语尚未形成学习基础。若学习者确认增加实操，顺序必须是“协议与前置机制 → 最小手写 server/client → SDK 对照”，不能用框架 API 的简短代替协议理解。

13. **提示词设计没有落点。** 应在 S5 新增明确子模块，先于 S6/S7 的框架模板对照：在原生消息结构之后依次加入 system prompt 职责、指令层次、少样本示例、输出约束与固定用例对照；提示词版本管理先用可追踪文本和评估记录实现，不另引入框架。安全边界不能仅靠提示词承诺。

14. **框架对照会与手写版本争用数据库和依赖，必须隔离。** 原生版本先完成①②，再进入 LangChain/LangGraph 对照；对照优先放独立环境或独立项目，不反向改写原生成果。
   - `PostgresSaver.setup()`、`PGVectorStore` 自建表与 Alembic 管理边界要先设计，必要时用 `include_name` 过滤，避免 autogenerate 提议 DROP。
   - `langchain-postgres` 与 pgvector 的版本兼容在选资源时实际核对，不沿用未经复核的固定版本结论。
   - 两项都写入 `TODO(RESOURCE-S6)`、`TODO(RESOURCE-S7)` 的调研范围，但框架技术债不阻塞原生原理阶段。
   - 框架特有的配置和 API 只用于对照“它封装了什么”，不提前变成原生阶段的前置知识。

15. **部署集成过度后移，但前移也不能跳过原理。** 可评估把最小部署拆到 S4 后：先讲进程、端口、反向代理、HTTPS 与备份，再使用对应工具；SSE、pgvector、checkpointer 等仍在各自原理之后逐项接入，S8 做完整整合与恢复演练。若选择内地服务器，ICP 备案等待期需提前纳入计划；Docker 是否学习要明确取舍。

16. **S4 与 SQLAlchemy 阶段3重复，但不能把 S4 改名为③层。** 学习者已确认“复用旧知识，只学新需求”：Session 依赖、模型分层、异常与回滚等前置先在阶段3讲清，S4 不重复带写，只用笔记和任务承载多实体、user_id 隔离、标签多对多及分页/过滤/排序等新需求。核心代码仍由学习者亲手实现，验收只按①②；载体另起目录，避免突破 `memory-sqlalchemy` 的既定范围。

17. **前端去留未定。** 现有前端绑定 `memory` 接口，S3 改模型后会失效。是否保留并重接前端，应在 S3 设计时确认；若保留，流式对话和审批界面也应复用已学前端能力，不让前端框架学习挤占后端与 AI 原理主线。

18. **S3 的 Pydantic 新题缺少与当前知识面貌衔接的台阶。** 当前只确认 `BaseModel` 基础，不能直接假定学习者已会 `field_validator`、`model_config`、嵌套模型和错误定位。出题前应先补按需复习，或把新题改成自带递进讲解的 L1→L2 题组；每项新 API 先讲输入、输出、错误和最小示例，再要求独立作答。

19. **S3 的认证重写缺少完整原理单元。** `DUMMY_HASH` 和随机 `SECRET_KEY` 只是症状；在空白重写注册/登录/JWT 前，还应先讲 HTTP 401 与认证边界、密码慢哈希、JWT 的 header.payload.signature、签名验证与无状态会话、OAuth2 Password Flow，再使用官方 Security 教程。否则即使接口跑通，②也只能复述框架模板。

## 三、文档与事实层面的直接修复项

| 位置 | 问题与处理方向 |
|---|---|
| `学习路线.md` §2、阶段总览及各阶段前进条件；`规范.md`；`GLOSSARY.md`；`学习背景.md`；`AGENTS.md`；`README.md`；`学习资源候选.md` | 删除全部③层及三层通过口径，只保留①②；同步清理“待③”“③抽查池”等状态。ADR 0011 等历史 ADR 由新 ADR 取代相关条款，不改写历史正文。 |
| 各周入口、Psets/Practice、SQLAlchemy 讲义与诊断材料 | 清理三层验收、③层抽查和“之后独立重做”的现行要求；历史诊断可保留当时用途，但不能继续引用③层作为后续安排。 |
| `学习路线.md`、`规范.md`、各阶段大纲与讲义 | 增加逐单元前置检查；删除示例中未讲授的语法、未学语句脚手架和“以后才学但先照抄”的用法。此项涉及资料重建，不能只改总原则。 |
| `学习路线.md` 学习主线、S2；知识全景依赖图 | 修正 SQL 与 SQLAlchemy 的弱依赖和实际倒置，按具体知识前置连接，而非只写“SQL 让位”；依赖图重画与已学模块补救档位联动。 |
| `学习路线.md:37`、`:64`、`:110` | 删除“进行中”“剩余模块”“模块4～8”等进度快照；进度只在学习背景维护。 |
| `学习路线.md:93` | Week 4～6 描述不准：Week 4 是视图与 CTE，触发器在必学 Week 3；“S2 模块5启动前”触发点已过去。 |
| `学习路线.md:128` | `DUMMY_HASH` 不应导向删除；它在用户不存在时用于假验证以防计时攻击，问题是定义后未调用。其余旧账项已核对。 |
| `学习路线.md:128` | 增加 `SECRET_KEY` 每次启动随机生成的问题；用户持久化后，重启会使旧令牌全部失效。 |
| `学习路线.md:131` | S3 是内存版，选章不应包含 ORM 集成；异步 SQLModel 内容与同步主线冲突。 |
| `学习路线.md:136` | S3 没有中间件内容，却在前进条件中要求解释中间件，应删除或先补真正的学习单元。 |
| `docs/adr/0002-…md` | 状态未说明被 ADR 0011 取代的部分，与 ADR 索引不一致。 |
| `GLOSSARY.md`“求职作品包” | 包含评估报告、恢复演示、运维手册，而 S9 交付物只列 README、架构说明、演示脚本，需统一。 |
| `sqlalchemy-exercise/阶段1/05-关系表达.md:55` | 锚点 `#外键与-pragma` 不存在，需修复断链。 |
| `README.md` 环境表 | 缺阶段2起必需的 PostgreSQL。 |
| `sqlalchemy-exercise/pyproject.toml` | 弃用包 `dotenv` 应改为 `python-dotenv`。 |

M 系列旧编号已清理干净，只剩 ADR 历史和 `TODO.md` 的作废说明。

## 四、学习者决策

### 已确认（2026-11-13）

- **SQLAlchemy 补救**：先补前置，按需重学；逐模块核对，不整体推倒，也不保留实质缺口。
- **S1 与阶段3衔接**：SQL Week 2～3 在 SQLAlchemy 阶段3前完成。
- **同步/异步基线**：重新评估异步主线；比较完整方案后再决定是否修改 D7，不预设继续同步或直接切异步。
- **S4 定位**：复用阶段3旧知识，不重复带写，只承载新实体与新需求；不设置③层。

### 仍需学习者确认

- **公网服务边界**：S8/S9 是否必须包含流式对话、会话持久化、配额限流和调用日志；其中真实 Key 公网服务的配额与日志不应缺省，流式和连续会话取决于产品形态。
- **D2 测试分工**：S9 全由 AI 写测试不利于面试解释；可改为学习者先亲手写 5～10 个，再由 AI 补全。
- **D9 MCP**：维持认知性了解，还是在工具原理之后增加最小实操。
- **部署顺序**：是否在 S4 后增加最小部署，S8 保留完整部署与恢复演练；Docker 是否纳入。
- **路线终点**：S9 之后是否增加简历、面试、基础算法等求职准备，还是明确不在本路线范围。
- **JD 分析时机**：建议 S5 启动前收集 20～30 条目标城市真实 JD，而不是等 S9 才第一次分析岗位匹配。
- **前端去留**：S3 是否同步重接现有前端，或继续把前端放到后续可选增强。

## 没能核实的

- **岗位要求**：原审查搜索工具额度用尽，招聘网站详情页抓不到正文，只取得搜索结果摘要；应以学习者收集的真实 JD 为准。
- **黑马课程**：ORM 是否异步只核对了标题，没有逐集核实；因此只把它列为选资源风险，不作为已确认事实。

## Sources

- [FastAPI: Concurrency and async / await](https://fastapi.tiangolo.com/async/)
- [FastAPI: OAuth2 with JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [FastAPI: Server-Sent Events](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- [FastAPI: SQL Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [Alembic: Auto Generating Migrations](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)
- [Alembic: The Importance of Naming Constraints](https://alembic.sqlalchemy.org/en/latest/naming.html)
- [pgvector README](https://github.com/pgvector/pgvector)
- [PostgreSQL: Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html)
- [CS50 SQL](https://cs50.harvard.edu/sql/)、[Week 4 notes](https://cs50.harvard.edu/sql/notes/4/)、[Week 5 notes](https://cs50.harvard.edu/sql/notes/5/)
- [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [LangGraph: Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [langgraph-checkpoint-postgres](https://github.com/langchain-ai/langgraph/tree/main/libs/checkpoint-postgres)
- [langchain-postgres](https://github.com/langchain-ai/langchain-postgres)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- DeepSeek：[Thinking Mode](https://api-docs.deepseek.com/guides/thinking_mode)、[Context Caching](https://api-docs.deepseek.com/guides/kv_cache)、[Pricing](https://api-docs.deepseek.com/quick_start/pricing)、[Quick Start](https://api-docs.deepseek.com/)
- 阿里云：[什么是 ICP 备案](https://help.aliyun.com/zh/icp-filing/product-overview/what-is-an-icp-filing)、[备案审核](https://help.aliyun.com/zh/icp-filing/user-guide/the-icp-record-review)
- B 站课程：[FastAPI 完整课程](https://www.bilibili.com/video/BV19iU4BpEa8/)、[黑马 FastAPI](https://www.bilibili.com/video/BV1zV2QBtE39/)
- PyPI：[dotenv](https://pypi.org/project/dotenv/)、[pgvector](https://pypi.org/project/pgvector/)
