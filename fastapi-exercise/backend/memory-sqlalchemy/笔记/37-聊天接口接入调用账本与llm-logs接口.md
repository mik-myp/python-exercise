# Memory v2 · 37：聊天接口接入调用账本与 `GET /llm-logs`

最近更新：2026-12-07

上一步把 `llm_call_logs` 账本表建进了数据库，这一步正式把它接进同步聊天和 SSE 流式聊天：不管是正常回复、上游报错、空正文还是推流期间会话被删除，都在账本里留底，并提供 `GET /api/v2/llm-logs` 供用户查看自己的调用流水。

---

## 1. 服务层演进：从返回 `str` 到 `LlmReply` 与 `LlmStreamStats`

### 同步调用：为什么用 `@dataclass`，而不用 Pydantic `BaseModel`？

以前 `generate_chat_reply()` 只返回正文 `str`。现在为了记账，还需要把 `req_model`、`res_model`、`finish_reason`、`prompt_tokens`、`completion_tokens` 和 `latency_ms` 一起带回路由。

返回 7 元组极难阅读也极易解包错位，用标准库 `@dataclass` 定义轻量对象 `LlmReply` 最合适。它和前面学过的 Pydantic `BaseModel` 分工很清楚：

| 对比项 | Pydantic `BaseModel` | 标准库 `@dataclass` |
|---|---|---|
| 适用边界 | **外部不可信边界**（HTTP 请求体/响应体） | **进程内模块间传值**（`services` → `routers`） |
| 核心职责 | 字段校验、类型转换、别名映射、JSON 序列化 | 轻量数据容器，自动生成 `__init__` 与类型提示（类比 TS 里的轻量结构对象），无校验开销 |

### 流式调用：用可变状态容器带出流尾账单

异步生成器 `async for piece in stream_chat_reply(...):` 每次只 `yield` 一小段文字，而 `usage`（token 数）和 `finish_reason` 要到流尾最后几帧才会出现：

1. 请求参数补上 `stream_options={"include_usage": True}`，让网关在流尾下发 token 统计；
2. 由调用方先建一个轻量的可变容器 `stats = LlmStreamStats()` 传进 `stream_chat_reply(messages, stats)`；
3. 生成器消费每个 `chunk` 时顺手把 `chunk.model`、`chunk.usage` 和 `choice.finish_reason` 写进 `stats`（**注意：`chunk.usage` 和 `chunk.model` 必须在 `if not chunk.choices: continue` 之前读取**）。

> **一个值得记住的账本边界（空正文是否真的扣了钱）**：如果推理模型把 `max_tokens` 全花在内部思考上导致正文为空，这笔调用其实**已经真实扣费**。流式路径下 `stats` 已经收到了流尾的 `usage` 与 `finish_reason`，可以直接一起记进 `error` 账单；而当前同步路径里 `generate_chat_reply()` 遇到空正文直接 `raise RuntimeError`，异常路径暂时记不到 `usage`（留作 `None`），后续需要精细算账时再把 `usage` 挂到自定义异常上即可。

### 服务层代码（[app/services/llm.py](../app/services/llm.py)）

```python
"""封装面向业务层的同步与异步 LLM 调用，以及 SSE 帧格式化工具。"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
import json
import time

from openai import AsyncOpenAI, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.config import API_KEY, BASE_URL, MODEL


@dataclass
class LlmReply:
    """同步调用的完整返回结果：正文与本次记账所需的模型、token、耗时信息。"""

    content: str
    req_model: str
    res_model: str | None = None
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_ms: int = 0


@dataclass
class LlmStreamStats:
    """流式调用过程中逐步收集的元信息容器，供流结束后写入调用日志。"""

    res_model: str | None = None
    finish_reason: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


def format_sse(payload: dict) -> str:
    """将事件字典打包成单帧 SSE 文本（保留中文原文，末尾必须带双换行分隔符）。"""
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def generate_chat_reply(messages: list[ChatCompletionMessageParam]) -> LlmReply:
    """发一次同步非流式对话请求，校验非空后返回正文与调用统计。"""
    # 1. 延迟校验 LLM 配置，避免纯数据库迁移和旧业务测试在导入期被卡住
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    # 2. 用 with 托管客户端连接池，perf_counter 测本次上游调用耗时（转整数毫秒入库）
    with OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:
        start = time.perf_counter()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=1000,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        # 3. 判空 choices 与正文，防止推理耗光或异常空回落库撞内容非空约束
        if not resp.choices:
            raise RuntimeError("模型返回正文为空")

        content = resp.choices[0].message.content or ""
        if content == "":
            raise RuntimeError("模型返回正文为空")

        # 4. 未返回 usage 时必须填 None 而不是 0：明确区分“上游没给统计”和“真消耗 0 token”
        return LlmReply(
            content=content,
            req_model=MODEL,
            res_model=resp.model,
            finish_reason=resp.choices[0].finish_reason,
            prompt_tokens=resp.usage.prompt_tokens if resp.usage else None,
            completion_tokens=resp.usage.completion_tokens if resp.usage else None,
            latency_ms=latency_ms,
        )


async def stream_chat_reply(
    messages: list[ChatCompletionMessageParam],
    stats: LlmStreamStats,
) -> AsyncIterator[str]:
    """发一次异步流式对话请求，逐段 yield 正文片段并把模型与账单回填到 stats。"""
    # 1. 真正发起流式调用前再校验 LLM 配置
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    # 2. 双层 async with 确保正常结束或客户端断连时立刻关闭上游连接；
    #    开启 include_usage 让网关在流尾下发 token 统计，通过可变容器 stats（类似前端传 ref 对象）带回给外层路由
    async with AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:  # noqa: SIM117
        async with await client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=1000,
            stream=True,
            stream_options={"include_usage": True},
        ) as stream:
            # 3. 必须先收 usage 和 model，再判空 choices：流尾统计帧的 choices 是 []，写反了会被 continue 跳过
            async for chunk in stream:
                if chunk.usage:
                    stats.prompt_tokens = chunk.usage.prompt_tokens
                    stats.completion_tokens = chunk.usage.completion_tokens

                if chunk.model:
                    stats.res_model = chunk.model

                if not chunk.choices:
                    continue

                choice = chunk.choices[0]
                if choice.finish_reason is not None:
                    stats.finish_reason = choice.finish_reason

                # 首帧和结束帧的 delta 可能为空或不含 content，先判空再取文本
                piece = choice.delta.content if choice.delta else None
                if piece:
                    yield piece
```

---

## 2. 写账本时的 3 个关键数据库细节

### 1. 关联 `assistant_message_id` 之前必须先 `flush()`

`ChatMessage.id` 用的是 Python 侧默认函数 `default=lambda: str(uuid4())`。在 SQLAlchemy 里，`default=` **不是在构造 `ChatMessage(...)` 时执行，而是在 `flush()` / `commit()` 发送 `INSERT` 时才生成**。

如果刚 `db.add_all([user_message, assistant_message])` 就直接读 `assistant_message.id`，拿到的会是 `None`；而且外键约束也要求父表 `chat_messages` 先于子表 `llm_call_logs` 发 `INSERT`。

正确顺序：`db.add_all([user_message, assistant_message])` → **`db.flush()`**（同事务先发 `INSERT` 并回填主键）→ `db.add(ok_llm_call_log)` → 统一 `db.commit()`。

### 2. 失败路径必须先 `commit()` 记账并释放连接，再抛 `502` / 发 `error` 帧

- **同步失败**：在 `except` 里先把 `status="error"` 的日志 `db.add(...)` + `db.commit()`，再 `raise HTTPException(502, ...)`；
- **流式失败（上游异常、空正文、或推流期间会话被删除）**：一律先开短事务写完账单、**退出 `with` 归还数据库连接**，然后再 `yield format_sse({"type": "error", ...})` 并 `return`。如果先 `yield` 再写库，客户端收到 `error` 立刻断连时，生成器可能来不及恢复执行就中断，导致漏记账。

### 3. 写错误日志时的两道防御

- **截断 `error_message`**：写成 `f"{type(exc).__name__}: {exc}"[:500]`，避免上游网关故障时返回整页 HTML 把日志字段撑爆；
- **兜底 `req_model`**：写成 `MODEL or "unconfigured"`，防止 `.env` 漏配 `LLM_MODEL`（空串）时，写错误日志二次撞上数据库的 `char_length(req_model) >= 1` 约束。

---

## 3. 路由记账增量改动与查账接口

### 3.1 查账响应 Schema（[app/schemas.py](../app/schemas.py)）

```python
class LlmCallLogPublic(BaseModel):
    """对外公开的单条 LLM 调用账本记录，映射 log_id 并隐藏 user_id。"""

    model_config = ConfigDict(from_attributes=True)

    log_id: str = Field(validation_alias="id")
    session_id: str | None = None
    assistant_message_id: str | None = None
    req_model: str
    res_model: str | None = None
    status: str
    finish_reason: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: int
    error_message: str | None
    created_at: datetime


class LlmCallLogListPublic(BaseModel):
    """当前用户的 LLM 调用流水列表响应。"""

    model_config = ConfigDict(from_attributes=True)

    items: list[LlmCallLogPublic]
```

### 3.2 同步与流式路由的记账增量（[app/routers/chat.py](../app/routers/chat.py)）

两个聊天路由前半段“校验会话归属、查历史、拼 `messages`、算 `seq`”与[笔记 34](34-最小会话接口与多轮对话落库闭环.md)、[笔记 35](35-FastAPI异步SSE流式聊天与连接释放原理.md)完全一致，这里只聚焦本步新增的**计时、失败留账、`flush()` 关联主键与查账接口**（完整文件见 [app/routers/chat.py](../app/routers/chat.py)）：

```python
# --- POST /api/v2/chat/sessions/{session_id}/messages（同步路由第 4～5 步）---

# 1~3. 校验归属、按 seq 查历史、拼 messages、算 user_seq / assistant_seq（同笔记 34）

# 4. 先调外部模型再写库；失败时先 commit 一条 error 账单，再返回 502（消息表零脏数据）
start = time.perf_counter()
try:
    llm_reply = generate_chat_reply(messages=messages)
except (RuntimeError, APIError) as exc:
    latency_ms = int((time.perf_counter() - start) * 1000)
    error_llm_call_log = LlmCallLog(
        user_id=current_user.id,
        session_id=session_id,
        # 兜底 "unconfigured"：防止 .env 漏配 MODEL="" 时撞数据库 char_length(req_model) >= 1 约束
        req_model=MODEL or "unconfigured",
        status="error",
        latency_ms=latency_ms,
        # 截断到 500 字：防止网关故障返回整页 HTML 把日志字段撑爆
        error_message=f"{type(exc).__name__}: {exc}"[:500],
    )
    db.add(error_llm_call_log)
    db.commit()
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="AI 模型失败",
    )

# 5. 先 flush 生成 assistant_message.id，再同事务写入 ok 账单并刷新会话活跃时间
user_message = ChatMessage(
    session_id=session_id, seq=user_seq, role="user", content=data.content
)
assistant_message = ChatMessage(
    session_id=session_id, seq=assistant_seq, role="assistant", content=llm_reply.content
)

db.add_all([user_message, assistant_message])
# 必须先 flush()：ChatMessage.id 的 default=uuid4() 是在发 INSERT 时才执行的；
# 不先 flush，下面 assistant_message.id 会是 None，且外键也会因为父行还没插而报错
db.flush()

ok_llm_call_log = LlmCallLog(
    user_id=current_user.id,
    session_id=session_id,
    assistant_message_id=assistant_message.id,
    req_model=llm_reply.req_model,
    res_model=llm_reply.res_model,
    status="ok",
    finish_reason=llm_reply.finish_reason,
    prompt_tokens=llm_reply.prompt_tokens,
    completion_tokens=llm_reply.completion_tokens,
    latency_ms=llm_reply.latency_ms,
)

db.add(ok_llm_call_log)
session.updated_at = datetime.now(UTC)
db.commit()

return {"user_message": user_message, "assistant_message": assistant_message}
```

流式接口 `event_generator()` 里的核心记账改造如下（注意 3 条失败分支全部先写完账单、退出 `with` 释放连接，再 `yield` `error` 帧）：

```python
# --- POST /api/v2/chat/sessions/{session_id}/messages/stream（event_generator 内部）---

async def event_generator() -> AsyncIterator[str]:
    """异步消费上游模型流并逐帧推送 delta，结束或失败后开短事务落库与记账。"""
    reply_parts: list[str] = []
    start = time.perf_counter()
    stats = LlmStreamStats()

    # 4. 推流期间零数据库连接占用；出错先开短连接落 error 账单，再发 error 事件退出
    try:
        async for piece in stream_chat_reply(messages, stats):
            reply_parts.append(piece)
            yield format_sse({"type": "delta", "content": piece})
    except (RuntimeError, APIError) as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        with SessionLocal() as log_db:
            error_llm_call_log = LlmCallLog(
                user_id=user_id,
                session_id=session_id,
                req_model=MODEL or "unconfigured",
                res_model=stats.res_model,
                status="error",
                finish_reason=stats.finish_reason,
                prompt_tokens=stats.prompt_tokens,
                completion_tokens=stats.completion_tokens,
                latency_ms=latency_ms,
                error_message=f"{type(exc).__name__}: {exc}"[:500],
            )
            log_db.add(error_llm_call_log)
            log_db.commit()
        yield format_sse({"type": "error", "detail": "AI 模型调用失败"})
        return

    # 正常退出流循环后立刻计算整次耗时，供空正文或正常落库复用
    latency_ms = int((time.perf_counter() - start) * 1000)
    assistant_content = "".join(reply_parts)
    if assistant_content == "":
        # 先写完账单（保留流尾已收到的 token 与 finish_reason）并归还连接，再 yield error 帧
        with SessionLocal() as log_db:
            error_llm_call_log = LlmCallLog(
                user_id=user_id,
                session_id=session_id,
                req_model=MODEL or "unconfigured",
                res_model=stats.res_model,
                status="error",
                finish_reason=stats.finish_reason,
                prompt_tokens=stats.prompt_tokens,
                completion_tokens=stats.completion_tokens,
                latency_ms=latency_ms,
                error_message="模型返回正文为空",
            )
            log_db.add(error_llm_call_log)
            log_db.commit()
        yield format_sse({"type": "error", "detail": "模型返回正文为空"})
        return

    # 5. 流正常结束后新开独立短事务：先 flush 拿到消息主键，再写入账单并退出 with 归还连接
    session_missing = False
    user_message_id = ""
    assistant_message_id = ""
    with SessionLocal() as write_db:
        write_session = write_db.scalar(
            select(ChatSession).where(
                ChatSession.user_id == user_id,
                ChatSession.id == session_id,
            )
        )
        if not write_session:
            # 推流期间会话被删除：消息无法落库，但模型已扣费，仍以 session_id=None 留存账单
            deleted_session_log = LlmCallLog(
                user_id=user_id,
                session_id=None,
                req_model=MODEL or "unconfigured",
                res_model=stats.res_model,
                status="error",
                finish_reason=stats.finish_reason,
                prompt_tokens=stats.prompt_tokens,
                completion_tokens=stats.completion_tokens,
                latency_ms=latency_ms,
                error_message="推流期间会话已被删除，消息未落库",
            )
            write_db.add(deleted_session_log)
            write_db.commit()
            session_missing = True
        else:
            user_message = ChatMessage(
                session_id=session_id, seq=user_seq, role="user", content=user_content
            )
            assistant_message = ChatMessage(
                session_id=session_id,
                seq=assistant_seq,
                role="assistant",
                content=assistant_content,
            )
            write_db.add_all([user_message, assistant_message])
            write_db.flush()

            ok_llm_call_log = LlmCallLog(
                user_id=user_id,
                session_id=session_id,
                assistant_message_id=assistant_message.id,
                req_model=MODEL,
                res_model=stats.res_model,
                status="ok",
                finish_reason=stats.finish_reason,
                prompt_tokens=stats.prompt_tokens,
                completion_tokens=stats.completion_tokens,
                latency_ms=latency_ms,
            )
            write_db.add(ok_llm_call_log)
            write_session.updated_at = datetime.now(UTC)
            write_db.commit()

            user_message_id = user_message.id
            assistant_message_id = assistant_message.id

    if session_missing:
        yield format_sse({"type": "error", "detail": "会话不存在"})
        return

    # 6. 数据库连接已归还，最后推一条携带消息 ID 的 done 事件收尾
    yield format_sse(
        {
            "type": "done",
            "user_message_id": user_message_id,
            "assistant_message_id": assistant_message_id,
        }
    )
```

### 3.3 查账接口 `GET /api/v2/llm-logs`

```python
@router.get(
    "/llm-logs",
    response_model=LlmCallLogListPublic,
    status_code=status.HTTP_200_OK,
)
def get_llm_logs(
    query: Annotated[NoQuery, Query()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """查询当前用户的 LLM 调用流水，按创建时间倒序、主键升序稳定排列。"""
    llm_logs = db.scalars(
        select(LlmCallLog)
        .where(LlmCallLog.user_id == current_user.id)
        .order_by(LlmCallLog.created_at.desc(), LlmCallLog.id.asc())
    ).all()

    return {"items": llm_logs}
```

---

## 4. 本步实战中踩到的 5 个经典坑

### 坑 1：`latency_ms` 只在 `except` 里赋值，正常路径必炸 `UnboundLocalError`

```python
# ❌ 只在 except 分支计算 latency_ms，成功分支读取时会直接报 UnboundLocalError
try:
    async for piece in stream_chat_reply(messages, stats):
        ...
except (RuntimeError, APIError) as exc:
    latency_ms = int((time.perf_counter() - start) * 1000)
    ...
# 正常走到下面写 ok_llm_call_log(..., latency_ms=latency_ms) 时变量尚未绑定

# ✅ start 放在 try 之前，正常走出 try 后立刻计算一次 latency_ms
start = time.perf_counter()
try:
    ...
except (RuntimeError, APIError) as exc:
    latency_ms = int((time.perf_counter() - start) * 1000)
    ...
latency_ms = int((time.perf_counter() - start) * 1000)
```

### 坑 2：流式漏收 `chunk.model`，导致账本里 `res_model` 永远是 `None`

流式响应里每一帧都带有 `chunk.model`，记账时别只盯 `chunk.usage` 和 `finish_reason`，顺手把 `if chunk.model: stats.res_model = chunk.model` 写上，才能对上路由组实际命中的上游模型。

### 坑 3：未返回 `usage` 时填了 `0` 而不是 `None`

```python
# ❌ 把缺失的 usage 记成 0，事后统计会误以为本次免费或 0 消耗
prompt_tokens=resp.usage.prompt_tokens if resp.usage else 0

# ✅ 缺失记 None，与真实数值 0 严格区分
prompt_tokens=resp.usage.prompt_tokens if resp.usage else None
```

### 坑 4：流式空正文分支先 `yield error` 再写库

如果先 `yield format_sse({"type": "error", ...})` 再 `with SessionLocal() as log_db:` 写库，客户端一旦收到 `error` 帧立刻断连，生成器后续代码可能不会执行。务必**先完成 `log_db.commit()` 退出 `with`，再 `yield` 帧并 `return`**。

### 坑 5：推流期间会话被删，在 `with write_db:` 里直接 `yield` 且漏记账单

```python
# ❌ 在 with 块内直接 yield 拖延归还连接，且丢掉了本次已经真实扣费的 token 账单
with SessionLocal() as write_db:
    ...
    if not write_session:
        yield format_sse({"type": "error", "detail": "会话不存在"})
        return

# ✅ 先以 session_id=None 落账并设标志位，退出 with 立刻归还连接，再发 error 帧
if not write_session:
    write_db.add(deleted_session_log)
    write_db.commit()
    session_missing = True
...
if session_missing:
    yield format_sse({"type": "error", "detail": "会话不存在"})
    return
```

---

## 5. 30 秒速查 Q&A

### Q1：写 `ok_llm_call_log` 关联 `assistant_message_id` 前，为什么必须先调用 `db.flush()`？

`ChatMessage.id` 的 `default=lambda: str(uuid4())` 是在 `flush()` / `commit()` 发 `INSERT` 时才触发的；不先 `flush()`，刚构造好的 `assistant_message.id` 仍是 `None`，且子表外键也会因父行尚未插入而报错。

### Q2：流式异常或空正文分支，为什么必须先写完 `error` 账单并退出 `with`，再 `yield error` 帧？

客户端收到 `error` 帧后可能会立刻断开连接，如果先 `yield` 再写库，生成器后续代码可能根本来不及执行，导致真实消耗的账单丢失。

### Q3：为什么内部传值用 `@dataclass`（`LlmReply`），而不是全都写 Pydantic `BaseModel`？

Pydantic `BaseModel` 负责不可信外部边界的校验与序列化；进程内 `services → routers` 传值用标准库 `@dataclass` 更轻量、零校验开销，又比多元素元组清晰防解包错位。

### Q4：上游没返回 `usage` 时，为什么必须把 token 字段记成 `None` 而不是 `0`？

`None` 表示“上游未提供统计（未知）”，`0` 表示“真消耗了 0 token”，混为一谈会让后续成本统计和排障失真。
