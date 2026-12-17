# Memory v2：生产级后端与 AI 演进载体

最近更新：2026-12-17

本目录是贯穿 [学习路线](../../../学习路线.md) Stage 1～4 的唯一主实战工程。Stage 1 先按 [v2 设计](DESIGN.md) 与 [共同接口契约](../API.md) 完成 FastAPI + PostgreSQL + SQLAlchemy + Alembic + `pytest`，随后增量演进 `reading_notes`、LLM、RAG 与 Agent。

**当前进度：Stage 1 与 Stage 2 已全部正式验收通关，Stage 3（RAG 知识检索系统）已完成 Step 1～6（RAG v2：中文全文倒排 + RRF 混合检索 + Cross-Encoder 重排 + 40 题四代同卷对照封档，后端自动化回归 `160 passed`），笔记 01～59 与 [RAG 演进路线图](RAG演进路线图.md) 全部定稿。** Stage 1 的 Step 8 剩余测试/整理联调、Step 9d `tests/test_notes.py`、Stage 2 Step 6c `practice/04_prompt_compare.py`、Step 8d `tests/test_llm_services.py` / `tests/test_chat_and_extract.py` 及 Stage 3 Step 1 `practice/07_text_chunking.py`、Step 3d/5/6 `tests/test_rag.py`、Step 4/5/6 `evals/rag_dataset.json` 扩充与 40 题升级 / `evals/metrics.py` 汇总整理 / `evals/run_rag_eval.py` 与 Step 6 源码注释命名整理/路线图由学习者授权 AI 补齐，其余全部业务表、接口、服务模块（含 `chunking.py` / `lexical.py` / `rag.py` / `rerank.py`）、核心评测函数与练习脚本均由学习者独立手写完成。

## 环境准备（Docker Compose + uv）

1. 启动 Docker Desktop，在本目录拉起 PostgreSQL 17（内置 `pgvector`，监听 `127.0.0.1:5433`，自动创建开发库 `memory_v2` 与测试库 `memory_v2_test`）：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
docker compose up -d
docker compose ps
```

2. 同步 Python 依赖并准备本地 `.env`（可参考 [.env.example](.env.example)，`.env` 已被 Git 忽略）：

```bash
uv sync
```

常用 Docker 命令：

- 查看数据库日志：`docker compose logs -f postgres`
- 停止容器（保留数据卷）：`docker compose stop`
- 停止并移除容器（数据卷仍在）：`docker compose down`
- 彻底清空数据库重来（会删除数据卷！）：`docker compose down -v`

## 运行与回归

在本目录启动开发服务，使用 `.env` 中的开发库：

```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

另一个终端进入 `fastapi-exercise/frontend`，运行 `pnpm run dev`。页面选择 **v2 数据库版 → 真实接口**。

CORS 默认允许 `http://localhost:5173` 和 `http://127.0.0.1:5173`。需要其他源时修改 `.env` 的 `CORS_ORIGINS`，逗号分隔后重启后端；SQL 日志默认关闭，确需排查时设 `DATABASE_ECHO=true`。

测试库须先按[笔记 19](笔记/19-为测试库应用现有Alembic迁移.md)应用现有迁移，再运行：

```bash
uv run pytest -q
```

测试会在导入应用前核对 `TEST_DATABASE_URL` 并切换本进程配置。每条业务用例通过外层事务和 SAVEPOINT 回滚，测试结束后测试库无脏数据残留。当前 fixture 仅支持串行请求，不用于并发压测。

真实浏览器验证使用测试库临时 schema，并自动启动、关闭三服务；请先释放 8001、8002、5173 端口。在本目录执行：

```bash
uv run --with playwright==1.65.2 python -m playwright install chromium
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```

脚本不会修改 `.env`，也不复用现有开发服务；正常结束或断言失败都会执行临时 schema 清理。隔离原理与联调踩坑见[笔记 24](笔记/24-前端真实联调踩坑与临时Schema隔离.md)。

## 当前代码入口

- `app/main.py`：应用、错误适配、CORS、健康检查与路由挂载。
- `app/routers/auth.py`、`tags.py`、`entries.py`、`notes.py`、`chat.py`、`rag.py`：认证、标签、书架、读书笔记、聊天/账本与 RAG 检索/问答路由。
- `app/services/llm.py`：LLM 同步/异步流式调用封装（含永久/瞬时故障分类、`max_retries=0` 显式指数退避加抖动与首帧前流式重试）及 SSE 帧格式化；`app/services/context.py`：显式 Context Budget 估算、倒序历史裁剪与孤儿保护；`app/services/quota.py`：复用账本的按用户每日调用配额守卫（支持 `DAILY_LLM_CALL_LIMIT` 环境变量动态覆盖）；`app/services/tools.py`：3 个强隔离只读查库工具与执行器；`app/services/chunking.py`：Markdown 规范化、围栏代码块状态机与标题栈解析、三层自然段/滑窗切分及确定性上下文前缀（`build_contextual_chunks`）；`app/services/lexical.py`：复合编号前置压扁、`jieba` 搜索引擎分词、停用词清理与 PostgreSQL `simple` `tsvector`/`tsquery` 构造；`app/services/rag.py`：双策略版本指纹、分批向量化、单篇笔记双轨（向量 + `search_tsv`）版本入库、`pgvector` 精确检索、PG 全文倒排检索、RRF 融合与双路混合检索；`app/services/rerank.py`：Cross-Encoder `/rerank` 精排（含线上/评测故障降级开关）与三档模式统一检索编排；`app/prompts.py`：同步/流式聊天系统提示词、带版本号的提取 Prompt 与 RAG 防注入结构化问答 Prompt 构造模块。
- `app/config.py`：进程配置与 `.env` 读取；`db.py`：Engine、Session 工厂与 Base。
- `evals/`：RAG 离线评估套件——静态考卷 `rag_dataset.json`（18 篇双用户语料 + 40 题 7 类场景）、确定性指标与安全门禁引擎 `metrics.py`、LLM-as-a-Judge 忠实度裁判 `judge.py`、隔离测试库一键跑分脚本 `run_rag_eval.py`（支持 `--chunk-strategy v0|v1` 与 `--retrieval-mode vector|hybrid|hybrid_rerank` 控制变量对照及严格 Rerank 防降级守卫）与历次成绩单 `reports/`（已封档同卷 `v0-baseline.json`、`v1-chunking.json`、`v2-hybrid.json` 与 `v2-hybrid-rerank.json`）。
- `practice/`：Stage 2～3 前置与实验脚本（`config.py`、`01_llm_raw_http.py`～`05_tool_calling_loop.py`、`06_embedding_basics.py`、`07_text_chunking.py`）。
- `tests/conftest.py`：测试库保护、跨请求事务隔离与公共夹具。

## 学习笔记

| 笔记 | 主题 |
|---|---|
| [01：Docker 基础与 PostgreSQL 环境](笔记/01-Docker基础与PostgreSQL环境.md) | Image/Container/Volume/端口映射与常用命令 |
| [02：最小数据库连接与 `Base`](笔记/02-最小数据库连接与Base.md) | `.env` 读取、`engine` / `SessionLocal` 与最简 `Base` |
| [03：核心 ORM 模型（逐表初版）](笔记/03-核心ORM模型.md) | 从简到繁逐张表实现 5 张核心模型与 DDL 核对 |
| [04：Alembic 原理、初始化与首版迁移](笔记/04-Alembic原理与首版迁移.md) | 为何需要 Alembic、`env.py` 接线、审阅踩坑与升降级闭环 |
| [05：约束命名约定与确定性排序规则](笔记/05-约束命名约定与确定性排序规则.md) | `NAMING_CONVENTION` 模板占位符详解、`collation="C"` 与代码演进对照 |
| [06：`yield` 依赖生命周期与同步/异步边界](笔记/06-yield依赖生命周期与同步异步边界.md) | 生成器暂停恢复、`get_db` 每请求 Session 托管、`def` 线程池 vs `async def` 事件循环 |
| [07：注册接口与唯一约束冲突处理](笔记/07-注册接口与唯一约束冲突处理.md) | `from_attributes=True`、先踩坑再处理 `IntegrityError`（`23505` + `rollback`）与 422 脱敏 |
| [08：登录接口与 JWT 签发](笔记/08-登录接口与JWT签发.md) | 按 `username` 查库、密码哈希与假哈希校验、统一 `401` 响应头与签发短期 JWT |
| [09：当前用户依赖链、Bearer 认证与模块职责边界](笔记/09-当前用户依赖链与Bearer认证.md) | `HTTPBearer(auto_error=False)`、JWT 验签、`db.get()`、`GET /users/me` 与单向依赖金字塔 |
| [10：标签创建与列表查询](笔记/10-标签创建与列表查询.md) | `Field(validation_alias="id")` 字段映射、复合唯一 `(user_id, name)`、SQL 归属隔离与确定性排序 |
| [11：标签重命名与删除](笔记/11-标签重命名与删除.md) | `WHERE id AND user_id` 防 403 泄密、改同名幂等、SQLAlchemy 脏检查与 `204` 空响应 |
| [12：添加书架记录与 `ON CONFLICT` 共享书目](笔记/12-添加书架记录与ON_CONFLICT共享书目.md) | `rating` 严格整数、`@model_validator` 跨字段日期校验、`ON CONFLICT DO NOTHING` 与并发竞态原理 |
| [13：书架记录详情（`JOIN` 查询）与删除](笔记/13-书架详情JOIN查询与删除.md) | `select(BookshelfEntry, Book).join(...)`、纵深防御查关联标签与删除不伤共享书目 |
| [14：书架部分更新、`MISSING` 哨兵与 `updated_at` 边界](笔记/14-书架部分更新与MISSING哨兵.md) | `MISSING` 区分省略与显式 `null`、合并原值日期校验（数组 422）与 `updated_at` 仅变化时更新 |
| [15：书架记录与标签的多对多关联](笔记/15-书架记录与标签多对多关联.md) | 双归属校验防跨用户拼接、复合主键冲突转 `409`、3 种 `404` 区分与 `204` 空响应 |
| [16：书架列表分页、联合筛选、搜索与防 N+1 查询](笔记/16-书架列表分页筛选与防N+1查询.md) | 按“分页与 `total` → 筛选搜索 → 确定性排序 → N+1 与批量 `IN`”四轮推进，含 `contains(autoescape=True)` 字面搜索 |
| [17：pytest 入门与第一个接口测试](笔记/17-pytest入门与第一个接口测试.md) | `pytest` 发现与执行、`assert`、`TestClient` 进程内 ASGI 调用与路径误写 `404` 排查 |
| [18：测试库隔离与独立连接](笔记/18-测试库隔离与独立连接.md) | `TEST_DATABASE_URL`、`make_url` 校验、只读事务查询 `current_database()` 与连接池释放 |
| [19：为测试库应用现有 Alembic 迁移](笔记/19-为测试库应用现有Alembic迁移.md) | 多库复用迁移、模块首次导入时机铁律与独立进程临时切库升级 `head` |
| [20：通过依赖替换让测试请求使用测试库](笔记/20-通过依赖替换让测试请求使用测试库.md) | `app.dependency_overrides` 替换 `get_db`、只读测试 Session 验库名与 `finally` 三处清理 |
| [21：让写库接口测试提交后仍可回滚](笔记/21-让写库接口测试提交后仍可回滚.md) | 外层事务 + `SAVEPOINT`、三层可见性验证，以及演进到 `conftest.py` 5 层公共 Fixture 体系 |
| [22：业务回归测试的 4 个实战套路](笔记/22-业务回归测试的4个实战套路.md) | `@pytest.mark.parametrize`、`monkeypatch` 造并发冲突、`before_cursor_execute` 防 N+1、直测数据库约束 |
| [23：轻量路由拆分、统一配置与 CORS 配置](笔记/23-轻量路由拆分统一配置与CORS配置.md) | `app/config.py` 分离校验、`APIRouter` 拆 3 个路由模块、`CORSMiddleware` 4 参数与两个经典 CORS 坑 |
| [24：前端真实联调踩坑与临时 Schema 隔离](笔记/24-前端真实联调踩坑与临时Schema隔离.md) | Alembic `%` 插值转义、前端日期框回车误提交修复，以及 PostgreSQL 临时 Schema 端到端联调隔离 |
| [25：`reading_notes` 建模与保数据增量迁移](笔记/25-reading_notes建模与保数据增量迁移.md) | 长篇笔记表设计取舍、`ondelete="SET NULL"`、`Mapped[str \| None]` 可空推导与双库保数据增量升级 |
| [26：`reading_notes` 创建、详情与可选外键归属防守](笔记/26-reading_notes创建与详情接口.md) | `NoteCreate`/`NotePublic`、独立路由模块挂载、`entry_id` 归属校验、不加三列联合唯一的原因与 `ON DELETE SET NULL` 实测 |
| [27：`reading_notes` 列表分页、筛选与字面搜索](笔记/27-reading_notes列表分页筛选与搜索.md) | 独立实现 `subquery` 统计 `total`、`contains(..., autoescape=True)` 字面搜索、按 `entry_id` 归属筛选与确定性排序 |
| [28：`reading_notes` 局部更新、删除与回归验收](笔记/28-reading_notes局部更新删除与回归验收.md) | `NoteUpdate` 与 `MISSING` 三态解绑/改绑、`updated_at` 精确刷新与 `tests/test_notes.py` 29 项回归 |
| [29：LLM 基础原理——Token、上下文窗口、生成机制与计费](笔记/29-LLM基础原理：Token、上下文窗口、生成机制与计费.md) | BPE 分词与对话模板开销、Prefill/Decode 两阶段、Prompt Caching、Context Window、采样参数与推理 token |
| [30：`httpx` 与 OpenAI-compatible 协议裸调](笔记/30-httpx与OpenAI兼容协议裸调.md) | `httpx.Client` 基础、无状态 `messages` 协议、`choices` 数组原因、`finish_reason` 截断与 `usage` 拆解 |
| [31：多轮对话状态与 SSE 流式传输原理](笔记/31-多轮对话状态与SSE流式传输原理.md) | 多轮消息梯形累加、HTTP 分块与 SSE 纯文本帧、`delta` / `include_usage` / `[DONE]` 与 `httpx.Client.stream` |
| [32：`openai` 官方 SDK 对照与异常/类型边界](笔记/32-openai官方SDK对照与异常类型边界.md) | SDK 5 项封装对照、`APIError`/`APIStatusError` 分层、`ChatCompletionMessageParam` 重载推导与流式边界 |
| [33：`chat_sessions` 与 `chat_messages` 最小建模与增量迁移](笔记/33-chat_sessions与chat_messages最小建模与增量迁移.md) | 最小两表设计、PostgreSQL `now()` 同事务时间戳坑与 `(session_id, seq)`、`CASCADE` 级联与双库保数据升级 |
| [34：最小会话接口与多轮对话落库闭环](笔记/34-最小会话接口与多轮对话落库闭环.md) | 配置延迟校验、`app/services/llm.py` 解耦、调外部 LLM 的短事务切分、4 个聊天接口与 6 个实战高频坑 |
| [35：FastAPI 异步 SSE 流式聊天与连接释放原理](笔记/35-FastAPI异步SSE流式聊天与连接释放原理.md) | `AsyncOpenAI` 异步生成器、`StreamingResponse` 两头短用库、HTTP 200 锁死与 `error` 帧、`write_db` 踩坑与 `curl -N` 实测 |
| [36：`llm_call_logs` 最小调用账本建模与增量迁移](笔记/36-llm_call_logs最小调用账本建模与增量迁移.md) | 账本与消息表分离、`req_model`/`res_model` 拆分、双 `SET NULL` 保护账单、失败可空推导与双库升级 `67dc0327e14d` |
| [37：聊天接口接入调用账本与 `GET /llm-logs`](笔记/37-聊天接口接入调用账本与llm-logs接口.md) | `LlmReply`/`LlmStreamStats`、`db.flush()` 先取主键、成功/失败全量落账与 `GET /llm-logs` |
| [38：结构化输出、受限解码与提示注入原理](笔记/38-结构化输出、受限解码与提示注入原理.md) | 格式翻车根因、受限解码（Token 掩码）三档约束、校验与有限次重试、提示注入纵深防御与 Prompt 版本化 |
| [39：读书笔记结构化提取、校验重试与记账闭环](笔记/39-读书笔记结构化提取、校验重试与记账闭环.md) | `NoteExtractData`、`response_format` 扩展、`model_validate_json` 校验、有限次错误回传重试与逐次独立记账 |
| [40：Prompt 版本化与固定样本 `v1 / v2` 量化对照](笔记/40-Prompt版本化与固定样本v1_v2量化对照.md) | `app/prompts.py` 抽离、`dedent`、`get_args(Literal)` 避坑、`-m` 运行与 6 条固定样本真实跑分对比 |
| [41：Tool Calling 底层原理、协议字段与工程红线](笔记/41-Tool_Calling底层原理、协议字段与工程红线.md) | “菜单派单”本质、`tools` 与 JSON Schema 字段逐项拆解、多轮消息配对铁律、推理字段回传与 5 条工程红线 |
| [42：独立多轮 Tool Calling 循环最小实验](笔记/42-独立多轮Tool_Calling循环最小实验.md) | `practice/05_tool_calling_loop.py` 完整闭环、并行工具与 token 增长观察、`status=None` 死代码与平均分分母踩坑 |
| [43：强隔离只读工具与聊天接口多轮 Tool Calling 接入](笔记/43-Memory_v2强隔离只读工具与聊天接口多轮Tool_Calling接入.md) | `LlmReply` 解耦、3 个 `user_id` 位置参数强隔离只读工具、7 个高频真坑详析、表设计权衡与 Pydantic 演进示范 |
| [44：Transformer、Embedding 与 Self-Attention 直觉原理](笔记/44-Transformer、Embedding与Self-Attention直觉原理.md) | 特征打分卡（Embedding）、寻人启事/工牌/真材实料（Q/K/V）、KV Cache 成因、长上下文衰减与代码/模型分工 |
| [45：显式 Context Budget 与长对话历史裁剪](笔记/45-显式Context_Budget与长对话历史裁剪.md) | 预算五段切分、保守估算、倒序保最新与 `pop(0)` 防孤儿、`422` 门口拦截、双提示词分离与 KV Cache 前缀稳定 |
| [46：上游故障分类与指数退避重试](笔记/46-上游故障分类与指数退避重试.md) | 永久/瞬时错二分、`max_retries=0`、`Retry-After` 封顶与 Jitter、裸 `raise` 与流式首帧前异步退避边界 |
| [47：按用户每日配额守卫与 Stage 2 流式测试隔离](笔记/47-按用户每日配额守卫与Stage2流式测试隔离.md) | 复用账本的 `429` 日配额守卫、FastAPI `StreamingResponse` 下 `get_db` 延迟关闭真坑与 `db.close()`、流式 `SessionLocal` 测试隔离 |
| [48：RAG 基础原理：切块、Embedding 与相似度度量](笔记/48-RAG基础原理：切块、Embedding与相似度度量.md) | RAG 开卷考试两阶段、切块与重叠推演、滑动窗口防碎尾巴与死循环、三种相似度尺子 2 维手算、模型锁死与阈值避坑 |
| [49：最小 Embedding 语义检索与固定窗口切块实验](笔记/49-最小Embedding语义检索与固定窗口切块实验.md) | `/v1/embeddings` 批量协议、`bge-m3` 归一化与跨字面语义检索实测、零联网切块脚本及 6 个真实踩坑详析 |
| [50：`documents` 与 `document_chunks` 建模及 `pgvector` 增量迁移](笔记/50-documents与document_chunks建模及pgvector增量迁移.md) | 两表拆分与多态来源 `source_type + source_id`、冗余 `user_id` 下推、`Vector(1024)` 模型与 Alembic 2 个 `pgvector` 真坑 |
| [51：内容指纹、版本原子切换与笔记向量化入库闭环](笔记/51-内容指纹、版本原子切换与笔记向量化入库闭环.md) | SHA-256 指纹防拼接碰撞、版本原子切换、职责分离与 32 条分批守卫、`POST /notes/{note_id}/index`、删笔记防幽灵清理与 6 个真坑 |
| [52：`pgvector` 精确向量检索与语义搜索接口](笔记/52-pgvector精确向量检索与语义搜索接口.md) | SQL 四道闸门下推、`distance_expr` 公式积木与执行顺序、`min_score` 换算、`POST /rag/search` 与 4 个实战真坑 |
| [53：可信引用回绑、无依据拒答与 RAG 问答闭环](笔记/53-可信引用回绑、无依据拒答与RAG问答闭环.md) | 0 命中短路拒答、`<context>/<question>` 防注入、服务端 `chunk_map` 白名单去重回绑、双不变量兜底、`POST /rag/ask` 与 5 个真坑 |
| [54：RAG 离线评估原理、指标引擎与动态配额隔离](笔记/54-RAG离线评估原理、指标引擎与动态配额隔离.md) | Eval vs `pytest`、跨版本 `note_id` 锚点、Recall@K / MRR / P50 / P95、三层判分漏斗、安全扫描边界、`DAILY_LLM_CALL_LIMIT` 动态配额与 `metrics.py` 真坑 |
| [55：LLM-as-a-Judge 忠实度裁判与 32 题 RAG v0 基线报告](笔记/55-LLM-as-a-Judge忠实度裁判与32题RAG_v0基线报告.md) | Judge 防注入与早退省钱、隔离测试库外层事务 + `SAVEPOINT` 跑分、`v0-baseline.json` 32 题成绩、`Q-13`/`Q-09` 案例与禁止词标尺避坑 |
| [56：Markdown 结构感知分块与 Contextual Chunking 实现](笔记/56-Markdown结构感知分块与Contextual_Chunking实现.md) | 固定窗口两大硬伤假数据推演、围栏代码块状态机与标题栈、三层正文切分、策略指纹接入、5 个编码真坑与 Prompt Caching/异步 Worker 权衡 |
| [57：40 题静态考卷升级与 RAG v0 到 v1 同卷量化对照](笔记/57-40题静态考卷升级与RAG_v0到v1同卷量化对照.md) | 天花板效应与 40 题 7 类重设计、`--chunk-strategy` 控制变量对照、`v0→v1` 同卷实测与 `Q-05`/`Q-20` 归因、小语料评估饱和与禁止词假阳性真坑 |
| [58：中文全文检索、GIN 倒排索引与 RRF 混合融合](笔记/58-中文全文检索、GIN倒排索引与RRF混合融合.md) | 纯向量精确词短板、PG `simple` 中文与负数连字符坑、`search_tsv` 与 B-Tree/GIN 对比、`lexical.py` 复合编号前置、RRF 假数据手算、`min_score` 陷阱与 4 个实战真坑 |
| [59：Cross-Encoder 重排、三档检索调度与 RAG v2 同卷量化对照](笔记/59-Cross-Encoder重排、三档检索调度与RAG_v2同卷量化对照.md) | Cross-Encoder vs Bi-Encoder 原理、`/rerank` 协议与 `fallback_on_error` 开关、`rerank.py` 三档漏斗编排、40 题四代同卷对照（`Q-20`/`Q-17`/`Q-02`/`Q-13`）与 4 个真坑 |

## 目录入口

- [RAG 演进路线图（v0 → v1 → v2）](RAG演进路线图.md)
- [协作约定](AGENTS.md)
- [v2 接口与模型设计](DESIGN.md) · [共同接口契约](../API.md)
- [v1 内存版基线](../memory/README.md) · [演示前端](../../frontend/README.md)
