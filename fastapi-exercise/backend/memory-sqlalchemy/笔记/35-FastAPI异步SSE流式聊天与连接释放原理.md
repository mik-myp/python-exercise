# Memory v2 · 35：FastAPI 异步 SSE 流式聊天与连接释放原理

最近更新：2026-12-07

上一篇跑通了同步非流式聊天接口，但每次都要等模型把整段回复全部生成完才一次性返回。这一步新增流式接口 **`POST /api/v2/chat/sessions/{session_id}/messages/stream`**（保留原非流式接口不动），把上游 `AsyncOpenAI` 的逐字流实时转发给客户端，并在流结束后再落库。

---

## 1. 异步生成器与 `StreamingResponse` 原理

### 为什么流式聊天不能全靠同步 `def` 线程池？

FastAPI 默认给普通 `def` 路由分配的线程池大小只有 40。如果 50 个用户同时开着流式聊天、每条连接挂 20 秒，线程池会立刻被占满，整个后端连健康检查都会排队卡死。

换成 **`AsyncOpenAI` + 异步生成器** 后，每次 `await` 等模型吐下一个 token 时，事件循环会立刻切去服务其他请求，单进程就能轻松同时维持几百条 SSE 连接。

### Python 异步生成器（对照前端 `async function*`）

| 概念 | 前端 JS / TS | Python |
|---|---|---|
| 定义异步生成器 | `async function* gen() { yield x; }` | `async def gen() -> AsyncIterator[str]: ... yield x` |
| 逐项消费 | `for await (const x of gen())` | `async for x in gen():` |
| 异步上下文释放 | 手动 `try / finally` | `async with AsyncOpenAI(...) as client:` |

FastAPI 的 `StreamingResponse(event_generator(), media_type="text/event-stream")` 原生支持异步生成器：生成器每 `yield` 一条 `"data: ...\n\n"` 字符串，Uvicorn 就立刻把这帧冲刷给客户端。

顺带设置两个标准防缓冲响应头：

- `Cache-Control: no-cache`：告诉浏览器和代理不要缓存事件流；
- `X-Accel-Buffering: no`：告诉后续的 Nginx 反向代理不要把多帧攒满缓冲区再发。

### 为什么后面代码里同时出现 `async with` 和 `await`？

看下面服务层代码时，最容易让人卡壳的是这行：

```python
async with await client.chat.completions.create(..., stream=True) as stream:
```

把它拆成两步就能看透，并不神秘：

```python
# 1. create() 本身是异步请求，先 await 发出 HTTP 请求并拿到响应头，返回 AsyncStream 对象
raw_stream = await client.chat.completions.create(..., stream=True)

# 2. 再用 async with 托管这个流对象，退出块（正常读完或中途断连）时自动 await 关闭上游连接
async with raw_stream as stream:
    async for chunk in stream:
        ...
```

### 一个实用的并发细节：路由外层为什么可以保留 `def`？

`create_stream_messages` 前半段还要用同步 SQLAlchemy `Session` 查会话归属和历史消息。如果把外层路由写成 `def`，但内部返回带 `async def event_generator()` 的 `StreamingResponse`：

- 前半段同步查库会跑在线程池里，不会阻塞事件循环；
- 路由返回后，Uvicorn 依然会在事件循环里异步驱动 `event_generator()`，兼顾了两边的好处。

---

## 2. 数据库连接铁律：“两头短用库，中间零占连接”

在 FastAPI 里，一旦路由函数执行完 `return StreamingResponse(...)`，路由函数本身就已经结束了——依赖 `Depends(get_db)` 托管的 `db` 连接要么会结束生命周期，要么会被漫长的流式等待白白霸占十几秒。

正确的数据流分成三段：

1. **推流前（毫秒级，在路由主体里）**：用路由的 `db` 校验归属、按 `seq ASC` 查历史，立刻把需要的全部数据提取成**纯 Python 值**（`messages`、`user_id`、`user_content`、`user_seq`、`assistant_seq`）；
2. **推流中（数秒到数十秒，在异步生成器里）**：只做 `async for` 消费上游 `AsyncOpenAI` 并 `yield` 给客户端，**全程不占任何数据库连接**；
3. **推流结束后（毫秒级）**：确认正常生成且正文非空，再临时开一个全新的 `with SessionLocal() as write_db:` 落库并立刻退出归还连接，最后 `yield` `done` 事件。

> **绝不要把外层路由的 `db` 或它查出来的 ORM 对象（`session`、`current_user`）带进 `event_generator()`。** 路由结束后原 `db` 会关闭，在生成器里访问旧 ORM 属性可能触发 `DetachedInstanceError`，或者在新的 `write_db` 上提交时静默不生效。
>
> **演进提示（Step 8d）**：后续在编写流式自动化测试时实测发现，当前 FastAPI 版本中 `yield` 依赖 `get_db` 实际会等到 `StreamingResponse` **推流完全结束**后才执行退出。因此在推流前提取完纯 Python 值后，源码已补充一行显式 `db.close()` 提前归还连接池，真正做到推流中零占连接，详见[笔记 47](47-按用户每日配额守卫与Stage2流式测试隔离.md)。

### 顺带解惑：`async def` 里直接写同步 `SessionLocal()`，和笔记 06 冲突吗？

如果你刚学完[笔记 06](06-yield依赖生命周期与同步异步边界.md)（`async def` 里不能跑同步阻塞 I/O），看到 `event_generator()` 结尾直接用了同步 `with SessionLocal() as write_db:` 一定会起疑。

这里是有意识的**阶段性务实取舍**：推流期间最耗时的 10～30 秒网络等待已经完全异步化，结尾落库只有两条轻量 `INSERT`（约 1～3 毫秒），为了避免这一步就整库引入 `asyncpg` 和 `AsyncSession` 双套引擎，先直接用同步短事务落盘；将来真需要扛更高并发时，只需把落库抽成小函数并用 FastAPI 的 `await run_in_threadpool(...)` 扔进线程池，或切换到异步引擎即可。

---

## 3. 流一旦开始，HTTP 状态码就锁死了

这是写 SSE 接口和普通 JSON 接口最容易忽略的协议边界：

### 校验必须前置

未登录（`401`）、请求体非法（`422`）、会话不存在或非本人（`404`）必须在返回 `StreamingResponse` **之前**抛 `HTTPException`，走标准 JSON 报错。

### 流中报错只能发 `error` 事件

一旦开始吐字，HTTP `200 OK` 响应头已经发出去了，生成器里绝不能再 `raise HTTPException(...)`（改不了状态码，只会让 Uvicorn 打未处理异常并硬断连接）。

此时只能 `yield` 一条 `error` 事件并 `return`，且**绝不把半截残缺内容落库**。

### 客户端中途停止或断连

客户端点“停止”或关闭页面时，Uvicorn 会中断异步生成器。

借助 `async with AsyncOpenAI(...)` 和 `async with await client.chat.completions.create(..., stream=True)`，上游 TCP 连接会被立刻关闭，不会在后台继续白烧模型 token。

我们后端统一把上游复杂的 `choices[0].delta` 整理成 3 种干净的 SSE 事件 JSON 给前端消费：

| 事件类型 | 帧示例（末尾必须带 `\n\n`） | 触发时机 |
|---|---|---|
| `delta` | `data: {"type": "delta", "content": "好的"}\n\n` | 模型每吐出一段非空正文 |
| `done` | `data: {"type": "done", "user_message_id": "...", "assistant_message_id": "..."}\n\n` | 整段回复生成完毕并成功落库后 |
| `error` | `data: {"type": "error", "detail": "AI 模型调用失败"}\n\n` | 流中途上游报错、返回空正文，或推流期间会话被删除 |

---

## 4. 完整实现代码

> **演进提示**：下面保留本步“接入调用账本之前”的最小流式实现；接入 `include_usage`、`LlmStreamStats` 与 `llm_call_logs` 记账后的增量改动见[笔记 37](37-聊天接口接入调用账本与llm-logs接口.md)。

### 4.1 服务层（[app/services/llm.py](../app/services/llm.py)）

```python
"""封装面向业务层的同步与异步 LLM 调用，以及 SSE 帧格式化工具。"""

from collections.abc import AsyncIterator
import json

from openai import AsyncOpenAI, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.config import API_KEY, BASE_URL, MODEL


def format_sse(payload: dict) -> str:
    """将事件字典打包成单帧 SSE 文本（保留中文原文，末尾必须带双换行分隔符）。"""
    # SSE 协议死规矩：必须以 "data: " 开头、"\n\n" 空行结尾作为帧边界；
    # ensure_ascii=False 让中文直接原样输出，不转成 \uXXXX，既省字节又方便 curl -N 肉眼调试
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def stream_chat_reply(
    messages: list[ChatCompletionMessageParam],
) -> AsyncIterator[str]:
    """发一次异步流式对话请求，逐段 yield 非空正文片段供上层 SSE 转发。"""
    # 1. 真正发起流式调用前再校验 LLM 配置（延迟校验，避免迁移和旧 CRUD 测试导入失败）
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    # 2. 双层 async with 确保流正常结束或客户端中途断连时，都能立刻关闭上游连接不继续扣费
    #    先 await create() 拿响应头和 AsyncStream 对象，再用 async with 托管流生命周期
    async with AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:  # noqa: SIM117
        async with await client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=1000,
            stream=True,
        ) as stream:
            # 3. 逐帧读取上游增量：空 choices 帧（如流尾统计帧）属于合法帧，必须跳过而不能抛错
            async for chunk in stream:
                if not chunk.choices:
                    continue

                choice = chunk.choices[0]

                # 首帧和结束帧的 delta 可能为 None 或不含 content；Pydantic 对象不能写 (delta or {}).content
                piece = choice.delta.content if choice.delta else None

                if piece:
                    yield piece
```

### 4.2 流式路由（[app/routers/chat.py](../app/routers/chat.py)）

```python
@router.post("/chat/sessions/{session_id}/messages/stream")
def create_stream_messages(
    query: Annotated[NoQuery, Query()],
    session_id: Annotated[str, Path()],
    data: Annotated[ChatMessageCreate, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """流式发送聊天消息：前置查库验权，推流中零占数据库连接，完成后短事务落库。"""
    # 1. 推流前先校验会话归属；此时响应头尚未发出，失败仍返回标准 404 JSON
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.user_id == current_user.id,
            ChatSession.id == session_id,
        )
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在",
        )

    # 2. 按 seq 升序查历史并拼出纯协议消息列表
    history = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.seq.asc())
    ).all()

    history_messages: list[ChatCompletionMessageParam] = [
        {"role": item.role, "content": item.content} for item in history
    ]
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"},
        *history_messages,
        {"role": "user", "content": data.content},
    ]

    # 3. 提前把后续要用的数据全部提取成纯 Python 基础值，绝不把旧 db 或 ORM 对象带进生成器，
    #    防止路由返回后旧 db 关闭，生成器延迟执行时访问 ORM 属性触发 DetachedInstanceError
    last_seq = history[-1].seq if history else 0
    user_seq = last_seq + 1
    assistant_seq = user_seq + 1
    user_content = data.content
    user_id = current_user.id

    async def event_generator() -> AsyncIterator[str]:
        """异步消费上游模型流并逐帧推送 delta，全部吐完后再开短事务落库。"""
        reply_parts: list[str] = []

        # 4. 推流期间零数据库连接占用；HTTP 200 响应头已发出，出错只能发 error 事件并终止，不写半截脏数据
        try:
            async for piece in stream_chat_reply(messages):
                reply_parts.append(piece)
                yield format_sse({"type": "delta", "content": piece})
        except (RuntimeError, APIError):
            yield format_sse({"type": "error", "detail": "AI 模型调用失败"})
            return

        assistant_content = "".join(reply_parts)
        if assistant_content == "":
            yield format_sse({"type": "error", "detail": "模型返回正文为空"})
            return

        # 5. 流正常结束后新开独立的毫秒级短事务落库，退出 with 立刻归还连接
        #    用标志位与纯字符串变量暂存结果，绝不在 with 块里直接 yield，防止网络等待拖延释放数据库连接
        session_missing = False
        user_message_id = ""
        assistant_message_id = ""
        with SessionLocal() as write_db:
            # 必须用 write_db 重新查出归属于当前 Session 的会话对象，
            # 不能直接改外面旧 db 查的 session.updated_at，否则 write_db 不追踪它、commit 不会发 UPDATE
            write_session = write_db.scalar(
                select(ChatSession).where(
                    ChatSession.user_id == user_id,
                    ChatSession.id == session_id,
                )
            )
            if not write_session:
                session_missing = True
            else:
                user_message = ChatMessage(
                    session_id=session_id,
                    seq=user_seq,
                    role="user",
                    content=user_content,
                )
                assistant_message = ChatMessage(
                    session_id=session_id,
                    seq=assistant_seq,
                    role="assistant",
                    content=assistant_content,
                )

                write_db.add_all([user_message, assistant_message])
                write_session.updated_at = datetime.now(UTC)
                write_db.commit()

                # 退出 with 前先取出纯字符串 ID，避免离开 Session 后访问 ORM 属性或拖延归还连接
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

    # 外层路由保持 def 让前段同步查库进线程池，内部异步生成器由 Uvicorn 在事件循环里驱动
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
```

---

## 5. 本步亲手踩过的 5 个经典流式坑

### 坑 1：在 `write_db` 里修改旧 `session` 或用旧 `db` 查询（`updated_at` 静默失效）

```python
# ❌ session 是外面旧 db 查出来的对象，write_db 根本不追踪它，commit 不会发 UPDATE
with SessionLocal() as write_db:
    write_db.add_all([user_message, assistant_message])
    session.updated_at = datetime.now(UTC)
    write_db.commit()

# ✅ 必须用 write_db 自己查出 write_session，再修改并提交
with SessionLocal() as write_db:
    write_session = write_db.scalar(
        select(ChatSession).where(
            ChatSession.user_id == user_id,
            ChatSession.id == session_id,
        )
    )
    ...
    write_session.updated_at = datetime.now(UTC)
    write_db.commit()
```

### 坑 2：流式里遇到 `if not chunk.choices:` 直接 `raise RuntimeError`

```python
# ❌ 只要遇到流尾统计帧或元数据帧（choices: []），整段回复会在最后一帧突然报错且无法落库
if not chunk.choices:
    raise RuntimeError("模型返回正文为空")

# ✅ 流式里空 choices 是合法帧，直接跳过；整段流结束后再判断拼接结果是否为空
if not chunk.choices:
    continue
```

### 坑 3：在 `event_generator()` 里 `raise HTTPException(404)`

响应头 `200 OK` 早就发出去了，生成器里抛 `HTTPException` 无法改回 `404`，只会让 Uvicorn 直接抛出异常并硬断连接。推流开始后的所有错误一律通过 `yield format_sse({"type": "error", ...})` 通知客户端并 `return`。

### 坑 4：把 `yield done` 放在 `with SessionLocal() as write_db:` 里面

如果在 `with` 块内部 `yield`，生成器会暂停等待网络写出，数据库连接会被多占住一段时间。应该在 `with` 块里取出 `user_message_id` 和 `assistant_message_id`，先退出 `with` 立刻释放连接，再 `yield` `done` 帧。

### 坑 5：在生成器内部再去读旧 `db` 查出来的 `current_user.id`

很多人会疑惑：“为什么要在外面多声明一行 `user_id = current_user.id`，不能直接在 `event_generator()` 里面写 `current_user.id` 吗？”

核心原因在于**闭包延迟执行 + SQLAlchemy ORM 对象的生命周期错位**：

1. **t = 0ms（路由主体执行时）**：执行 `return StreamingResponse(event_generator())` 时，生成器函数体里的代码**一行都还没跑**。
2. **t = 1ms（路由返回后）**：原请求依赖 `get_db()` 关闭，此时 `current_user` 变成脱离 Session 的游离对象（Detached Instance）。
3. **t = 5000ms（流式吐完所有字后）**：`event_generator()` 才真正跑到 `current_user.id`。如果该 ORM 对象属性处于过期状态，SQLAlchemy 会试图通过原 `db` 发 SQL 补查，发现 `db` 已关闭就直接抛出 `DetachedInstanceError`。

如果在 **t = 0ms（生成器外面、`db` 还活着时）**就提前执行 `user_id = current_user.id`，闭包捕获的只是一个普通不可变字符串 `str`，和 SQLAlchemy / 旧 `db` 彻底解耦，永远不会炸。（`data` 是纯内存的 Pydantic 对象，不依赖数据库 Session，提取 `user_content` 更多是为了让生成器依赖的外部数据保持清晰。）

---

## 6. 用 `curl -N` 调试 SSE 打字机效果

Swagger UI 会等整个 HTTP 响应结束才渲染结果框，看不出实时吐字效果。调试流式接口要用 `curl -N`（`--no-buffer`，禁用输出缓冲）：

```bash
curl -N -X POST "http://127.0.0.1:8002/api/v2/chat/sessions/<你的SESSION_ID>/messages/stream" \
  -H "Authorization: Bearer <你的TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"content": "请用两句话说明什么是异步生成器。"}'
```

正常情况下终端会逐行实时蹦出：

```text
data: {"type": "delta", "content": "异步"}

data: {"type": "delta", "content": "生成器"}

...

data: {"type": "done", "user_message_id": "...", "assistant_message_id": "..."}
```

---

## 7. 30 秒速查 Q&A

### Q1：为什么流式聊天接口不能用外层路由的 `db` 在生成器里直接落库？

外层路由返回 `StreamingResponse` 时生成器代码还没跑，要么 `db` 会随漫长推流白白霸占连接池十几秒，要么路由结束后访问旧 ORM 对象（如 `current_user.id`）直接炸 `DetachedInstanceError`。

### Q2：流式推送途中上游报错了，为什么不能在 `event_generator()` 里 `raise HTTPException(502)`？

一旦开始推流，HTTP `200 OK` 响应头就已经发出去了，改不了状态码；生成器里抛异常只会硬断连接，必须改成 `yield format_sse({"type": "error", ...})` 并 `return`。

### Q3：为什么要在 `with SessionLocal() as write_db:` 里重新查一次 `write_session`？

外层路由查出来的 `session` 绑定在旧 `db` 上，新的 `write_db` 根本不追踪它；直接改旧 `session.updated_at` 再 `write_db.commit()` 不会发出任何 `UPDATE` SQL。

### Q4：为什么不能把 `yield done` 放进 `with SessionLocal() as write_db:` 里面？

生成器遇到 `yield` 会暂停等待网络发送，把 `yield` 留在 `with` 里会拖延数据库连接归还；应先取出纯字符串 ID、退出 `with` 释放连接后再 `yield`。
