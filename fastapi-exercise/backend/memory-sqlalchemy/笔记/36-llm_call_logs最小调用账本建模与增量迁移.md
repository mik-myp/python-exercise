# Memory v2 · 36：`llm_call_logs` 最小调用账本建模与增量迁移

最近更新：2026-12-07

同步聊天和 SSE 流式聊天跑通后，马上暴露出一个真实痛点：每次调完模型，请求耗时、输入/输出 token 以及报错原因全都在内存里一闪而过，数据库里查不到账，出故障也无从排查。

这一步按“先做最小实现、按需生长”的原则，新增只增不改的调用流水表 **`llm_call_logs`**（缓存命中、推理 token、首字延迟等更细指标留到后续优化时再按需扩展）。

---

## 1. 为什么不把 token 和耗时直接塞进 `chat_messages`？

业务消息表和 API 调用日志表的职责完全不同，混在一张表里很快就会撞墙：

- **调用失败没有 `assistant` 消息**：遇到 `429` 限流、超时或模型空回时，我们不会往 `chat_messages` 写脏数据，但这次失败的耗时和报错原因必须留底排障。
- **一次业务操作可能对应多次模型调用**：后面做结构化输出重试或 Tool Calling 循环时，一条用户提问背后往往会往返调模型 2～5 次，聊天消息和调用日志本质是一对多关系。
- **删会话不能抹掉消费账单**：用户删掉某个聊天窗口时，`chat_messages` 可以级联清空，但历史 token 消费和调用记录不能跟着蒸发。

---

## 2. 最小表结构的 4 个关键取舍

### 1. 拆开 `req_model` 与 `res_model`

使用网关路由组（如 `auto/deepseek-v4.1-flash`）时，请求发出去的模型名和响应实际承接的上游模型名（如 `workbuddy/deepseek-v4.1-flash`）并不一致：

- `req_model`：**非空**，记录本次请求指定的模型；
- `res_model`：**可空**，成功时记录响应实际返回的模型，调用失败拿不到响应时留 `NULL`。

### 2. 两个关联外键都用 `ondelete="SET NULL"`

`session_id`（指向 `chat_sessions.id`）和 `assistant_message_id`（指向 `chat_messages.id`）都设为**可空 + `ondelete="SET NULL"`**：

- 非聊天场景（例如后续“从读书笔记提取结构化书摘”）或调用失败时，本来就没有对应的会话或助手消息；
- 当用户删除整个会话（并级联删除 `chat_messages`）时，外键不会阻止删除，数据库会自动把日志里的关联 ID 置为 `NULL`，消费账本完整保留（`user_id` 始终 `NOT NULL`）。

### 3. 从“调用失败时能拿到什么”倒推可空性

| 字段 | 成功时 | 失败时 | 可空 |
|---|---|---|---|
| `user_id` / `req_model` / `status` / `latency_ms` / `created_at` | 一定有 | 一定有（耗时从发起算到报错） | 否 |
| `res_model` / `finish_reason` / `prompt_tokens` / `completion_tokens` | 通常有 | 拿不到响应 | **是** |
| `error_message` | 无（`NULL`） | 记录简短异常类型与原因 | **是** |

### 4. 数据库层最小兜底约束

- `req_model` 长度 `>= 1`；
- `status` 严格限定为 `'ok'` 或 `'error'`；
- `prompt_tokens`、`completion_tokens` 允许 `NULL`，非空时必须 `>= 0`；
- `latency_ms` 必填且 `>= 0`。

---

## 3. ORM 模型代码（[app/models.py](../app/models.py)）

```python
class LlmCallLog(Base):
    """LLM 调用流水账本表：记录每次真实模型调用的耗时、token 与成败，删会话不删账单。"""

    __tablename__ = "llm_call_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # 归属用户始终非空，确保按用户统计调用量与配额时数据不丢失
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    # 关联会话与助手消息均可空且 SET NULL：支持非会话场景与失败留底，删会话级联删消息时不伤账本
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chat_sessions.id", ondelete="SET NULL")
    )
    assistant_message_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    # 区分请求模型（如网关路由组 auto/...）与实际响应模型（失败时为空）
    req_model: Mapped[str] = mapped_column(String(100), nullable=False)
    res_model: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    # 停止原因与 token 消耗在拿不到完整响应时允许留 NULL（严格区分“未知 NULL”与“真消耗 0”）
    finish_reason: Mapped[str | None] = mapped_column(String(32))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    # 整次调用耗时（毫秒），无论成功还是超时报错，只要有 perf_counter 起点就能算出来，所以非空
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("char_length(req_model) >= 1", name="req_model_not_empty"),
        CheckConstraint("status IN ('ok', 'error')", name="status_valid"),
        # 允许 NULL（未知），非空时必须 >= 0，防止脏负数混进账本
        CheckConstraint(
            "prompt_tokens IS NULL OR prompt_tokens >= 0", name="prompt_tokens_valid"
        ),
        CheckConstraint(
            "completion_tokens IS NULL OR completion_tokens >= 0",
            name="completion_tokens_valid",
        ),
        # 约束语义为耗时非负（沿用首版迁移中的约束名，不触发重建约束）
        CheckConstraint("latency_ms >= 0", name="latency_ms_not_empty"),
    )
```

---

## 4. 生成、审阅与双库保数据升级

生成增量迁移脚本：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv run alembic revision --autogenerate -m "add llm_call_logs table"
```

生成的迁移版本为 `7b411c337dff → 67dc0327e14d`（[67dc0327e14d_add_llm_call_logs_table.py](../alembic/versions/67dc0327e14d_add_llm_call_logs_table.py)）。重点核对：

- `down_revision` 接在 `7b411c337dff`（聊天两表）之后，纯增量不动已有 8 张表；
- `session_id`、`assistant_message_id` 外键均带 `ondelete='SET NULL'` 且为 `nullable=True`；
- `created_at` 虽未显式写 `nullable=False`，SQLAlchemy 2.x 已从 `Mapped[datetime]` 自动推导为 `nullable=False`。

依次升级开发库与测试库：

```bash
# 1. 升级开发库 memory_v2
uv run alembic upgrade head
uv run alembic current

# 2. 临时切换 DATABASE_URL 升级测试库 memory_v2_test
(set -a && source .env && export DATABASE_URL="$TEST_DATABASE_URL" && uv run alembic upgrade head && uv run alembic current)
```

---

## 5. 30 秒速查 Q&A

### Q1：为什么不直接把 token 和耗时字段加在 `chat_messages` 表里，而要单独建 `llm_call_logs`？

调用失败没有 `assistant` 消息、一次提问背后可能有多轮重试或工具调用（一对多），而且删聊天会话时不能把真实消费账单一起抹掉。

### Q2：为什么 `llm_call_logs` 里要拆开 `req_model` 和 `res_model`？

网关路由组（如 `auto/...`）下发请求模型与实际承接上游模型并不一致；请求失败拿不到响应时 `res_model` 允许为 `NULL`，而 `req_model` 始终必填。

### Q3：`session_id` 和 `assistant_message_id` 为什么用 `ondelete="SET NULL"` 而不是 `CASCADE`？

既支持非会话场景（如笔记结构化提取），又能保证用户删会话级联删消息时，账本记录只把外键置 `NULL` 而不丢失历史 token 消耗（`user_id` 始终非空）。
