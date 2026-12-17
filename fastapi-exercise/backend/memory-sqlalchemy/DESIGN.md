# Memory v2 · 领域模型与接口设计

状态：**持续演进设计（Stage 1～Stage 2 已全部通关，Stage 3 已落地 Step 1～5 · RAG v1 结构感知分块与 40 题同卷 Eval 对照）**；真实进度见[学习背景](../../../学习背景.md)

最近更新：2026-12-16

配合[共同接口契约](../API.md)阅读。所有接口相对于 `/api/v2`，与 v1（[memory/DESIGN.md](../memory/DESIGN.md)）在数据库、配置与 JWT 密钥上完全隔离。

> **编写口径**：已落地模块（当前 11 张表与 30 个接口）与磁盘源码、Alembic 迁移严格对齐；尚未启动的阶段（Stage 3 Step 6+ 与 Stage 4）只在第 9 节划定演进边界，不提前画死未实现阶段的字段细节。

---

## 1. 目标与业务范围

Memory v2 是贯穿[学习路线](../../../学习路线.md) Stage 1～4 的唯一主实战载体——从 PostgreSQL 个人书架后端起步，逐步生长为带长篇读书笔记、多轮 LLM 对话、调用账本、RAG 知识检索与审批型 Agent 的个人阅读助手。

- **Stage 1（已验收通关）**：用户认证、共享书目、个人书架记录、个人标签与多对多关联、长篇读书笔记（`reading_notes`），全部使用 PostgreSQL + SQLAlchemy + Alembic + `pytest`。
- **Stage 2（已验收通关）**：多轮聊天会话与消息持久化（`chat_sessions` / `chat_messages`）、同步与异步 SSE 流式对话（含显式 `db.close()` 提前释放前段连接）、独立 LLM 调用账本（`llm_call_logs`）与查账接口、读书笔记结构化提取（版本化 Prompt `app/prompts.py` + JSON Mode + Pydantic 校验 + 有限次重试 + 逐次记账 + 固定样本 `v1/v2` 对照）、多轮 Tool Calling 循环与 3 个强隔离只读查库工具（`list_my_books` / `get_my_reading_stats` / `search_my_notes`）、显式 `Context Budget` 倒序裁剪与门口 `422` 拦截、上游故障分类与指数退避 + Jitter 重试，以及复用账本的按用户每日 `429` 配额守卫。
- **仍不纳入范围**：管理后台、作者独立表、ISBN、封面上传、标签合并、账号共享、refresh token 或社交功能。

---

## 2. 已落地实体关系与数据库模型（11 张表）

```mermaid
erDiagram
    USER ||--o{ BOOKSHELF_ENTRY : owns
    BOOK ||--o{ BOOKSHELF_ENTRY : describes
    USER ||--o{ TAG : owns
    BOOKSHELF_ENTRY ||--o{ ENTRY_TAG : has
    TAG ||--o{ ENTRY_TAG : classifies
    USER ||--o{ READING_NOTE : writes
    BOOKSHELF_ENTRY ||--o{ READING_NOTE : links
    USER ||--o{ CHAT_SESSION : owns
    CHAT_SESSION ||--o{ CHAT_MESSAGE : contains
    USER ||--o{ LLM_CALL_LOG : incurs
    CHAT_SESSION ||--o{ LLM_CALL_LOG : references
    CHAT_MESSAGE ||--o{ LLM_CALL_LOG : links
    USER ||--o{ DOCUMENT : indexes
    DOCUMENT ||--o{ DOCUMENT_CHUNK : splits
```

全库主键统一采用服务端生成的字符串 UUID（`String(36)`），约束统一通过 `MetaData(naming_convention=...)` 稳定命名，并由 Alembic 增量迁移管理（`9dfa25c224fa` → `b199249b3480` → `7b411c337dff` → `67dc0327e14d` → `8f58c7bc4038`）。

### 2.1 Stage 1 首期 5 表：`users`、`books`、`bookshelf_entries`、`tags`、`entry_tags`

#### `users`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | `String(36)`，主键 | 服务端生成 UUID |
| `username` | `String(50)`，非空，唯一，`C` 排序规则 | 按共同契约去两端空白后保存 |
| `password_hash` | `String`，非空 | Argon2 密码哈希，只供内部认证 |

#### `books`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | `String(36)`，主键 | 共享书目 ID |
| `title` | `String(200)`，非空，`C` 排序规则 | 清理后书名 |
| `author` | `String(100)`，非空，`C` 排序规则 | 清理后作者显示名 |

- `UNIQUE (title, author)`：采用 `C` 排序规则做区分大小写、确定性的精确比较，不依赖部署环境默认排序规则；
- 输入清理（Unicode 去两端空白）由应用层负责，数据库 `CHECK` 与唯一约束做最终兜底；不提供修改或删除共享书目接口。

#### `bookshelf_entries`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | `String(36)`，主键 | 个人书架记录 ID |
| `user_id` | 外键 → `users.id`，非空 | 用户归属 |
| `book_id` | 外键 → `books.id`，非空 | 对应共享书目 |
| `status` | 非空，默认 `want`，`CHECK` 限定三态 | `want` / `reading` / `finished` |
| `rating` | 可空整数，`CHECK` 为 `NULL` 或 `1～5` | 个人评分 |
| `started_at` | 可空日期 | 开始阅读日期 |
| `finished_at` | 可空日期 | 结束阅读日期 |
| `created_at` | 非空带时区时间，服务端生成 | 创建时间 |
| `updated_at` | 非空带时区时间，服务端维护 | 仅个人记录字段变化时更新 |

- `UNIQUE (user_id, book_id)`；两个日期同时非空时须满足 `started_at <= finished_at`（应用层合并原值校验 + 数据库 `CHECK` 双保护）；
- 空 PATCH、同值 PATCH 以及标签增删改关联均不刷新 `updated_at`。

#### `tags` 与 `entry_tags`

| 表和字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `tags.id` | `String(36)`，主键 | 标签 ID |
| `tags.user_id` | 外键 → `users.id`，非空 | 标签归属 |
| `tags.name` | `String(50)`，非空，`C` 排序规则 | 清理后的标签名称 |
| `tags.created_at` | 非空带时区时间，服务端生成 | 创建时间 |
| `entry_tags.entry_id` | 外键 → `bookshelf_entries.id`，`CASCADE` | 书架记录 ID |
| `entry_tags.tag_id` | 外键 → `tags.id`，`CASCADE` | 标签 ID |

- `tags` 设 `UNIQUE (user_id, name)`；不同用户可有同名标签；
- `entry_tags` 以 `(entry_id, tag_id)` 为复合主键；删书架或删标签仅级联清关联，不伤对方和共享书目；
- 关联标签前服务端必须同时确认记录与标签都归属当前用户。

### 2.2 Stage 1 增量表：`reading_notes`（长篇读书笔记）

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | `String(36)`，主键 | 笔记 ID |
| `user_id` | 外键 → `users.id`，非空 | 笔记归属 |
| `entry_id` | 可空外键 → `bookshelf_entries.id`，`SET NULL` | 可选关联的个人书架记录 |
| `title` | `String(200)`，非空，`char_length >= 1` | 笔记标题 |
| `content` | `Text`，非空，`char_length >= 1` | 长篇正文 / 书摘（Stage 3 RAG 语料来源） |
| `created_at` / `updated_at` | 非空带时区时间 | 仅字段实际变更时刷新 `updated_at` |

- 删除书架记录时通过 `ondelete="SET NULL"` 保留长篇笔记本身，只解除关联；
- 同一用户对同一本书可写多篇笔记，因此不对 `(user_id, entry_id, title)` 设唯一约束。

### 2.3 Stage 2 上半场增量表：`chat_sessions`、`chat_messages`、`llm_call_logs`

#### `chat_sessions` 与 `chat_messages`

| 表和字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `chat_sessions.id` | `String(36)`，主键 | 会话 ID |
| `chat_sessions.user_id` | 外键 → `users.id`，非空 | 会话归属 |
| `chat_sessions.title` | `String(200)`，非空，默认 `"新对话"`，`char_length >= 1` | 会话标题 |
| `chat_sessions.created_at` / `updated_at` | 非空带时区时间 | 每轮落库后刷新 `updated_at` |
| `chat_messages.id` | `String(36)`，主键 | 消息 ID |
| `chat_messages.session_id` | 外键 → `chat_sessions.id`，非空，`CASCADE` | 所属会话（删会话级联清消息） |
| `chat_messages.seq` | `Integer`，非空，`seq >= 1` | 会话内严格递增序号，配合 `UNIQUE(session_id, seq)` |
| `chat_messages.role` | `String(20)`，非空，`IN ('system','user','assistant','tool')` | 预留 `'tool'` 供 Step 7 Tool Calling 使用 |
| `chat_messages.content` | `Text`，非空，`char_length >= 1` | 消息正文 |
| `chat_messages.created_at` | 非空带时区时间 | 创建时间 |

- PostgreSQL 中 `func.now()` 返回事务开始时间，同事务插入的 `user` 和 `assistant` 消息时间戳完全相同，因此消息排序统一以 `seq ASC` 为准。

#### `llm_call_logs`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | `String(36)`，主键 | 调用流水 ID |
| `user_id` | 外键 → `users.id`，非空 | 消费归属用户，始终保留 |
| `session_id` | 可空外键 → `chat_sessions.id`，`SET NULL` | 关联会话（非聊天或删会话后置 `NULL`） |
| `assistant_message_id` | 可空外键 → `chat_messages.id`，`SET NULL` | 关联助手回复（失败或删会话后置 `NULL`） |
| `req_model` | `String(100)`，非空，`char_length >= 1` | 请求指定的模型名或网关路由组 |
| `res_model` | `String(100)`，可空 | 响应实际承接的上游模型名 |
| `status` | `String(20)`，非空，`IN ('ok', 'error')` | 本次调用成败 |
| `finish_reason` | `String(32)`，可空 | 如 `"stop"` / `"length"` |
| `prompt_tokens` / `completion_tokens` | 可空整数，`NULL` 或 `>= 0` | 未知填 `NULL`，不与真实 `0` 混淆 |
| `latency_ms` | `Integer`，非空，`>= 0` | 整次上游调用耗时（毫秒） |
| `error_message` | `Text`，可空 | 失败时截断保存简短异常信息（≤ 500 字） |
| `created_at` | 非空带时区时间 | 记录时间 |

### 2.4 Stage 3 Step 2 增量表：`documents`、`document_chunks`（`pgvector`）

| 表和字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `documents.id` | `String(36)`，主键 | 知识库文档 ID（更新正文时原地更新，ID 稳定不变） |
| `documents.user_id` | 外键 → `users.id`，非空 | 文档归属 |
| `documents.source_type` | `String(32)`，非空，`IN ('reading_note')` | 多态来源类型（未来可扩展 `markdown` / `pdf`） |
| `documents.source_id` | `String(36)`，非空，`char_length >= 1` | 源记录 ID（不设固定单表外键，删笔记时同事务联动清理） |
| `documents.title` | `String(200)`，非空，`char_length >= 1` | 标题快照 |
| `documents.content_checksum` | `String(64)`，非空，`char_length = 64` | 标题 + 正文 + 模型 + 切块参数 + `chunk_strategy` + `lexical_strategy` 的 SHA-256 指纹 |
| `documents.active_version` | `Integer`，非空，`>= 1` | 当前对外生效切片版本（向量算完才入库，无空壳草稿态） |
| `documents.created_at` / `updated_at` | 非空带时区时间 | 仅版本更新时刷新 `updated_at` |
| `document_chunks.id` | `String(36)`，主键 | 切片 ID |
| `document_chunks.document_id` | 外键 → `documents.id`，非空，`CASCADE` | 所属文档，删文档级联清空切片 |
| `document_chunks.user_id` | 外键 → `users.id`，非空 | 冗余归属用户，供检索单表 SQL `WHERE user_id = :uid` 下推 |
| `document_chunks.version` | `Integer`，非空，`>= 1` | 切片所属版本号 |
| `document_chunks.chunk_index` | `Integer`，非空，`>= 0` | 块顺序号（从 0 起） |
| `document_chunks.content` | `Text`，非空，`char_length >= 1` | 切片内容（v1 零改表合存 `文档/章节/内容` 确定性上下文前缀） |
| `document_chunks.embedding_model` | `String(100)`，非空，`char_length >= 1` | 生成该向量的模型名（防跨模型混搜） |
| `document_chunks.embedding` | `Vector(1024)`，非空 | `pgvector` 原生 1024 维语义向量 |
| `document_chunks.search_tsv` | `TSVECTOR`，可空 | `jieba` 复合编号前置分词后的 PostgreSQL `simple` 词袋列，建 `GIN` 倒排索引 `ix_document_chunks_search_tsv`（迁移 `c93b0e6300e1`） |
| `document_chunks.created_at` | 非空带时区时间 | 创建时间 |

- `documents` 设 `UNIQUE (user_id, source_type, source_id)`；`document_chunks` 设 `UNIQUE (document_id, version, chunk_index)`；
- 增量更新遵循“短读判指纹 → 释放读事务 → 事务外切块与 32 条分批向量化 → 单短写事务原地切版本 + 插新块 + 删 `version != next_version` 旧块”。

---

## 3. 书架与标签契约（Stage 1 已验收）

公共健康检查、注册、登录、当前用户接口见[共同接口契约](../API.md)。以下全部接口均需认证，拒绝额外字段与未知查询参数。

### 3.1 书架接口

| 方法与路径 | 请求体 / 查询参数 | 成功响应 | 其他状态 |
|---|---|---|---|
| `POST /entries` | `EntryCreate` | 201，`EntryPublic` | 401、409、422 |
| `GET /entries` | `offset` / `limit` / `q` / `status` / `tag_id` / `sort` | 200，分页对象 | 401、404、422 |
| `GET /entries/{entry_id}` | 无 | 200，`EntryPublic` | 401、404 |
| `PATCH /entries/{entry_id}` | `EntryUpdate`（`MISSING` 区分省略与显式 `null`） | 200，`EntryPublic` | 401、404、422 |
| `DELETE /entries/{entry_id}` | 无 | 204，空响应 | 401、404 |

核心规则速览：

- **创建并发安全**：先 `INSERT ... ON CONFLICT DO NOTHING` 再查共享书目，同一事务内创建个人记录；重复收藏返回 `409`；
- **校验细节**：`rating` 为严格 JSON 整数 `1～5`；`PATCH` 省略保留原值、显式 `null` 清空可空字段、`{}` 合法无变化；合并原值后校验日期顺序，冲突返回数组形 `422`；
- **查询与排序**：`q` 为区分大小写字面子串（转义 `%`、`_`、`\`）；`tag_id` 不存在或非本人返回 `404`；固定按 `created_at` + `entry_id ASC` 确定性排序，批量 `IN` 防 N+1；
- **公开响应**：隐藏 `user_id`；`tags` 按 `created_at ASC, tag_id ASC` 排序。

### 3.2 标签接口

| 方法与路径 | 请求 | 成功响应 | 其他状态 |
|---|---|---|---|
| `POST /tags` | `{"name":"Python"}` | 201，`TagPublic` | 401、409、422 |
| `GET /tags` | 无查询参数 | 200，`TagPublic[]` | 401、422 |
| `PATCH /tags/{tag_id}` | `{"name":"后端"}` | 200，`TagPublic` | 401、404、409、422 |
| `DELETE /tags/{tag_id}` | 无 | 204，空响应 | 401、404 |
| `PUT /entries/{entry_id}/tags/{tag_id}` | 无请求体 | 204，空响应 | 401、404、409 |
| `DELETE /entries/{entry_id}/tags/{tag_id}` | 无请求体 | 204，空响应 | 401、404 |

- 同用户重名返回 `409`；改回原名为无变化成功；关联前双归属校验，重复关联 `409`，未关联解除返回 `404`。

---

## 4. 读书笔记接口（Stage 1 增量，已验收）

| 方法与路径 | 请求体 / 查询参数 | 成功响应 | 其他状态 |
|---|---|---|---|
| `POST /notes` | `NoteCreate`（`title`、`content`、可选 `entry_id`） | 201，`NotePublic` | 401、404、422 |
| `GET /notes` | `offset` / `limit` / `q` / `entry_id` / `sort` | 200，`NoteListPublic` | 401、404、422 |
| `GET /notes/{note_id}` | 无 | 200，`NotePublic` | 401、404 |
| `PATCH /notes/{note_id}` | `NoteUpdate`（`MISSING` 三态支持改绑/解绑 `entry_id`） | 200，`NotePublic` | 401、404、422 |
| `DELETE /notes/{note_id}` | 无 | 204，空响应 | 401、404 |
| `POST /notes/{note_id}/extract` | 无请求体（Stage 2 Step 6b 新增） | 200，`NoteExtractPublic` | 401、404、422、429、502 |
| `POST /notes/{note_id}/index` | 无请求体（Stage 3 Step 2 新增） | 200，`NoteIndexPublic` | 401、404、422、502 |

- 传入 `entry_id` 创建、筛选或改绑时，均校验该书架记录归属当前用户，非本人或不存在统一返回 `404`；
- `GET /notes` 的 `q` 在 `title` 与 `content` 上执行字面包含匹配（`autoescape=True`），`total` 为过滤后、分页前总数；
- `DELETE /notes/{note_id}` 在删除笔记的同一事务内按 `(user_id, source_type="reading_note", source_id=note_id)` 联动删除知识库 `documents`（触发 `document_chunks` 级联清理），杜绝已删笔记残留幽灵切片；
- `POST /notes/{note_id}/index` 先校验笔记归属，再调用 `app/services/rag.py` 的 `index_reading_note` 完成 SHA-256 指纹判定（未变返回 `skipped`、首次返回 `indexed`、改写或换模型/切块参数后原子切换版本并清理旧块返回 `updated`）；
- `POST /notes/{note_id}/extract` 先按 `(id, user_id)` 验权，再调用 `app/prompts.py`（默认 `v2`）以 `<note_content>` 定界包裹正文并附带 `NoteExtractData.model_json_schema()` 调模型（`response_format={"type": "json_object"}`），经 `model_validate_json()` 严格校验；校验失败时回传报错最多重试 2 次（总上限 3 次），每次真实模型往返均独立记入 `llm_call_logs`（`session_id` 与 `assistant_message_id` 为 `NULL`）。

---

## 5. 聊天与调用账本接口（Stage 2 已验收）

| 方法与路径 | 请求 | 成功响应 | 其他状态 |
|---|---|---|---|
| `POST /chat/sessions` | `ChatSessionCreate`（`title` 可省或 `null`，回退 `"新对话"`） | 201，`ChatSessionPublic` | 401、422 |
| `GET /chat/sessions` | 无查询参数 | 200，`ChatSessionListPublic` | 401、422 |
| `GET /chat/sessions/{session_id}/messages` | 无查询参数 | 200，`ChatMessageListPublic` | 401、404、422 |
| `POST /chat/sessions/{session_id}/messages` | `ChatMessageCreate`（非空 `content`） | 201，`ChatTurnPublic` | 401、404、422、429、502 |
| `POST /chat/sessions/{session_id}/messages/stream` | `ChatMessageCreate` | 200，`text/event-stream` | 401、404、422、429（推流前） |
| `GET /llm-logs` | 无查询参数 | 200，`LlmCallLogListPublic` | 401、422 |

### 核心工程边界

- **显式 `Context Budget` 与 KV Cache 前缀稳定（Step 8b）**：统一在调用上游前经 `app/services/context.py` 扣减 `输出预留(1000) + 工具预留(同步600/流式0) + system + 本轮输入 + 2`，剩余预算倒序保留最新历史、遇到装不下立即 `break` 且用 `pop(0)` 弹掉头部孤儿 `assistant`；本轮输入超预算直接返 `422`（零账单）；静态不变的 `system_prompt` 固定放首位以最大化命中 Prefix Cache；流式使用独立的 `STREAM_CHAT_SYSTEM_PROMPT` 避免无工具时幻觉。
- **上游故障分类、显式指数退避与按用户每日配额（Step 8c～8d，Step 4 动态化）**：`OpenAI` / `AsyncOpenAI` 统一传 `max_retries=0` 关掉黑盒重试，仅对超时/断连/`408`/`429`/`5xx` 最多重试 2 次（优先尊重 `Retry-After` 并封顶 5 秒，否则 `base × 2^attempt + jitter`），`400/401/403/404` 零重试并裸 `raise` 保留排错现场；流式仅在未吐出首字前允许异步退避重连；调模型入口在 `404` 校验之后均经 `app/services/quota.py` 按 UTC 当日 `llm_call_logs` 条数拦截超限请求返回 `429`（支持通过环境变量 `DAILY_LLM_CALL_LIMIT` 在离线评测进程内临时放大配额，未配置时默认 50）。
- **调用外部 LLM 不占写事务与多轮 Tool Calling 循环（Step 7）**：同步接口 `POST /chat/sessions/{session_id}/messages` 支持最多 `MAX_TOOL_ROUNDS = 4` 轮只读工具调用（`list_my_books` / `get_my_reading_stats` / `search_my_notes`），`user_id` 仅由服务端位置参数强注入且绝不暴露给模型 Schema；工具轮次先独立 `commit()` 记账并在执行完只读查询后 `db.rollback()` 避免 `idle in transaction`；撞到上限或上游异常直接返 `502`，消息表零脏数据、已发生调用全量留账；`chat_messages` 仅落最终 `user`/`assistant`（中间工具不混入续聊历史，避免陈旧工具结果污染上下文）。
- **SSE 流式“两头短用库，中间零占连接”**：推流前校验归属、配额与预算并提取纯 Python 基础值，随后**显式调用 `db.close()` 提前归还前段只读连接**（防止 FastAPI 等 `StreamingResponse` 结束才退出 `get_db` 导致长占连接），绝不把外层 `db` 或 ORM 对象带入 `event_generator()`；推流中全程零数据库连接；结束或失败后新开独立短事务落库/留账并先退出 `with` 释放连接，再发尾帧。
- **SSE 统一帧契约**（响应头附带 `Cache-Control: no-cache` 与 `X-Accel-Buffering: no`）：
  - `data: {"type": "delta", "content": "..."}\n\n`（增量正文）
  - `data: {"type": "done", "user_message_id": "...", "assistant_message_id": "..."}\n\n`（落库成功收尾）
  - `data: {"type": "error", "detail": "..."}\n\n`（推流中异常、空正文或会话已删除；先写完 `error` 账单再发帧）
- **查账隔离**：`GET /llm-logs` 仅返回当前用户流水，按 `created_at DESC, id ASC` 稳定排序；删除会话触发 `SET NULL`，账单仍完整保留。

---

## 6. RAG 知识库检索与问答接口（Stage 3 · RAG v2 已验收）

| 方法与路径 | 请求 | 成功响应 | 其他状态 |
|---|---|---|---|
| `POST /rag/search` | `RagSearchRequest`（`query`、`top_k: 1～20`、可选 `min_score: -1～1`、`mode: vector\|hybrid\|hybrid_rerank`，默认 `"vector"`） | 200，`RagSearchPublic` | 401、422、502 |
| `POST /rag/ask` | `RagAskRequest`（`question`、`top_k: 1～10`、可选 `min_score: -1～1`、`mode: vector\|hybrid\|hybrid_rerank`，默认 `"vector"`） | 200，`RagAskPublic` | 401、422、429、502 |

### 核心工程边界

- **Markdown 结构感知分块与双策略指纹（Step 5～6）**：由 `app/services/chunking.py` 完成规范化、围栏代码块状态机与标题栈解析、三层自然段/滑动窗口切分及确定性 `文档/章节/内容` 前缀拼装；`app/services/lexical.py` 负责复合编号压扁前置（防 32 词截断）+ `jieba` 搜索引擎分词 + 停用词清理；`compute_document_checksum` 同时纳入 `chunk_strategy`（`markdown_contextual_v1`）与 `lexical_strategy`（`jieba_simple_v1`），算法或分词升级时旧笔记自动失效重建并经版本原子切换清除旧块；
- **SQL 层四道闸门下推（向量路与全文路双路强隔离）**：`search_user_chunks`（向量）与 `search_user_chunks_lexical`（PG `search_tsv @@ tsquery` 走 `GIN` 倒排索引）均在 SQL `WHERE` 层强制下推 `DocumentChunk.user_id == uid`、`Document.user_id == uid` 与 `DocumentChunk.version == Document.active_version`（向量路额外锁死 `embedding_model` 与可选 `distance <= 1.0 - min_score`），确定性排序截断并在解包纯 dataclass 后立即 `db.rollback()` 释放只读事务；
- **两阶段漏斗、RRF 融合与 Cross-Encoder 精排（Step 6 · RAG v2）**：`search_user_chunks_hybrid` 按上宽下窄原则两路各自放大捞取至少 `max(top_k*3, 20)` 条候选，用无量纲 `rrf_fuse`（`k=60`，`1/(k+rank)` 跨路累加）融合去重，**`min_score` 仅透传给向量路、绝不误杀最高约 `0.0328` 的 RRF 分数**；`app/services/rerank.py` 单向依赖 `rag.py`，`retrieve_user_chunks` 按 `mode` 统一调度，`hybrid_rerank` 先放宽捞出 `max(top_k*3, 15)` 条候选池再经 `rerank_chunks` 直连 `/rerank` 精排，通过 `fallback_on_error` 做到线上默认 `True` 优雅退回 RRF 保可用、离线评测强制 `False` 立刻抛错防造假；
- **鉴权/配额后立即放事务与可信引用防伪造**：路由进入后先解包 `user_id`（`/rag/ask` 入口执行每日 `429` 配额检查）并 `db.rollback()` 释放读事务；`/rag/ask` 检索为空时短路返回 `answered=False`、`attempts=0`（零 LLM 费用）；有候选切片时以 `<context>`/`<question>` 防间接注入隔离、要求模型只输出 `RagAnswerData`（`strict=True` 布尔 `answered` 与 `cited_chunk_ids`），在 `MAX_ATTEMPTS` 内校验重试并逐次记账；服务端按本轮白名单字典 `chunk_map` 去重回绑权威标题/原文并守住双不变量。

---

## 7. 核心验收场景

### 已验收基线（Stage 1～Stage 3 · RAG v2：`160 passed` + 浏览器 v2 联调）

1. 共享书目并发创建（`ON CONFLICT DO NOTHING`）不重复建书，同用户重复收藏返回 `409`；
2. 全接口跨用户隔离（读写改删、关联标签、绑定笔记、会话消息、笔记提取、查账配额与知识库建索引/检索/问答全部严格按用户隔离）；
3. `PATCH` 三态（省略 / 显式 `null` / 新值）、跨字段日期校验、字面搜索 `%`/`_`/`\` 与批量 `IN` 防 N+1；
4. 删书架不伤共享书目与标签、`reading_notes` 与 `llm_call_logs` 通过 `SET NULL` 保留，删笔记同事务联动清理 `documents`/`document_chunks` 杜绝幽灵切片，约束失败事务自动回滚；
5. Stage 2 全链路自动化回归（`tests/test_llm_services.py` + `tests/test_chat_and_extract.py`）：`Context Budget` 裁剪与防孤儿、永久/瞬时错分类与同步/流式故障桩退避、多轮 `seq` 续聊、多轮 Tool Calling 与越权直传/4 轮硬熔断、SSE 流式帧契约与中途删会话留账、结构化提取错误回传重试，以及每日 `429` 配额守卫；
6. Stage 3 · RAG v0/v1/v2 全链路自动化回归（`tests/test_rag.py`，36 项用例零联网）：覆盖内容指纹防碰撞与双策略联动、Markdown 围栏/标题栈分块与上下文前缀、增量版本切换与删笔记防幽灵、`pgvector` 与 `search_tsv`/`GIN` 双路隔离检索、`lexical.py` 复合编号前置防 32 词截断、RRF 跨路反超/破平局、`min_score` 仅拦向量路、Cross-Encoder `/rerank` 重排回绑与 `fallback_on_error` 降级/严格双分支、三档 `mode` 路由与 `422` 校验、白名单引用回绑与 `429`/`502` 故障边界；
7. Stage 3 · Step 4～6 离线 Eval Harness 40 题四代同卷对照（`evals/run_rag_eval.py --chunk-strategy v0|v1 --retrieval-mode vector|hybrid|hybrid_rerank --with-judge`）：隔离测试库外层事务 + `SAVEPOINT` 零残留跑完 18 篇语料与 40 题 7 类场景——`v0-baseline.json`（`39/40`、目标块密度 `47.5%`、P50 `1787ms`）→ `v1-chunking.json`（`40/40`、密度 `53.8%`、P50 `1836ms`）→ `v2-hybrid.json`（**`40/40`**、密度 **`55.6%`**、P50 `2150ms`、零额外模型费拉升 `Q-20` 至 `#1`）→ `v2-hybrid-rerank.json`（`38/40`、**`MRR 100.0%`**、密度 **`59.4%`**、安全红线 `0/0 PASS`、P50 `3108ms` / P95 `8249ms`，实证 `Q-17` 纠偏与 `Q-02` 一句三问挤掉边缘块的真实权衡）。

### Stage 2～3 v2 刻意简化的已知边界（留待后续阶段按需补齐）

- `llm_call_logs` 暂未单独拆分 `cached_tokens` 与 `reasoning_tokens` 列，以及按模型单价自动折算费用列（后续结合 Stage 3/4 Eval 成本报表按需增量迁移）；
- 长对话历史当前采用零成本、确定性的滑动窗口倒序裁剪，暂未引入模型自动摘要（留待 Stage 4 结合 `user_memories` 长期记忆协同设计）；
- RAG v2 沿用零改表合存（`document_chunks.content` 直接存带 `文档/章节/内容` 前缀的切片），同步笔记入库与精确向量全扫（未建 HNSW 索引），Query Rewrite / Multi-Query 拆问、抽取式上下文压缩、HNSW 多租户过滤实验、文档导入（MD/PDF）及 Redis 异步 Worker 留待 Stage 3 后续迭代结合离线 Eval 指标对比推进。

---

## 8. 技术边界与运行基线

- 基础设施：Docker Compose 运行 PostgreSQL 17（内置 `pgvector` 扩展），开发库与测试库严格分离；
- 运行模型：普通同步 ORM 路由保持 `def`（走 FastAPI 线程池），流式上游调用采用 `AsyncOpenAI` + 异步生成器（外层路由保持 `def` 让前段查库进线程池）；
- 配置校验：`app/config.py` 对 `SECRET_KEY` 与 `LLM_*` 采用延迟校验，避免纯迁移或旧业务测试在模块导入期被阻塞。

---

## 9. 后续演进蓝图（Stage 3 调优～Stage 4，按需生长）

以下模块按[学习路线](../../../学习路线.md)逐阶段增量扩展，进入对应 Step 时再按最小实现设计具体表结构与接口，**不在当前文档提前定死字段**：

| 阶段 | 拟增量能力 | 核心数据与工程边界 |
|---|---|---|
| **Stage 3**（RAG 知识检索） | 基于 `reading_notes` + 导入 MD/PDF 的 `documents` / `document_chunks`（`pgvector`） | `checksum` + `version` 增量更新防新旧混杂；SQL 层 `WHERE user_id` 权限下推；只吐 `chunk_id` 服务端回绑原文；离线 Eval + 安全一票否决门禁 |
| **Stage 4**（Agent、Memory 与 MCP） | `user_memories`、`reading_tasks`、`action_approvals`、极简 `trace`/`spans`、MCP Server 与部署 | 长期记忆隔离与显式遗忘；Agentic RAG；应用层 Runtime 熔断与父子 Trace；PG 行锁原子抢占 + 参数快照防篡改 + 业务事实/审计/Checkpoint 三态分离；LangGraph 对照与轻量 Skills/Subagent 专题 |

参考资料：[SQLAlchemy：Session 与事务](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html)、[PostgreSQL：唯一约束](https://www.postgresql.org/docs/current/ddl-constraints.html#DDL-CONSTRAINTS-UNIQUE-CONSTRAINTS)、[Pydantic：序列化与 exclude_unset](https://docs.pydantic.dev/latest/concepts/serialization/#excluding-and-including-fields-based-on-their-value)。
