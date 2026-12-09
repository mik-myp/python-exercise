# Memory v2 · 31：多轮对话状态与 SSE 流式传输原理

最近更新：2026-12-07

上一篇已经跑通单轮非流式请求，但真实聊天应用马上会遇到两个绕不开的问题：怎么让模型“记住”刚才聊过什么，以及怎么让回答像打字机一样逐字蹦出来，而不是盯着空白干等十几秒？

这一步先把多轮上下文演进和 SSE（Server-Sent Events）底层传输协议讲透，再用 `httpx` 的流式接口亲眼抓出服务器推过来的原始文本帧。

---

## 1. 多轮对话的真相：服务端无状态，成本呈梯形累加

LLM HTTP 接口本身不存会话状态。所谓“多轮记忆”，其实是调用方把历史对话按时间顺序维护成一个列表，每一轮都整包重新发过去：

- **第 1 轮发送**：`[system, user_1]` → 收到 `assistant_1`
- **第 2 轮发送**：`[system, user_1, assistant_1, user_2]` → 收到 `assistant_2`
- **第 3 轮发送**：`[system, user_1, assistant_1, user_2, assistant_2, user_3]` → 收到 `assistant_3`

如果第 2 轮忘记把 `user_1` 和 `assistant_1` 拼回去，模型就会彻底失忆。

> **多轮对话的隐性账单规律**：每多聊一轮，前面所有旧对话都要再当一次 `prompt_tokens` 重发一遍。聊 10 轮的总输入消耗不是 10 倍，而是近似 `1 + 2 + ... + 10` 的**平方级累加**。这也是为什么前缀缓存（Prompt Caching）和后续的上下文裁剪如此重要。

---

## 2. SSE（Server-Sent Events）底层原理

笔记 29 讲过，大模型 Decode 阶段本来就是一个 token 一个 token 往外吐的。非流式接口只是服务端把所有 token 全部攒齐、算好总长度（`Content-Length`），再一次性把整包 JSON 发回来。

要做到“算完一点就推一点”，靠的是 HTTP 协议自带的分块传输与 **SSE 文本流协议**。

### 对比普通 HTTP、SSE 与 WebSocket

| 维度 | 普通 HTTP 响应 | SSE（Server-Sent Events） | WebSocket |
|---|---|---|---|
| 通信方向 | 一问一答，整包返回 | **单向长推**（服务端 → 客户端） | 全双工双向推送 |
| 传输底座 | 标准 HTTP + `Content-Length` | 标准 HTTP + `Transfer-Encoding: chunked` | 需协议升级（`ws://`）与独立心跳 |
| 响应头特征 | `application/json` | `text/event-stream` | 升级为 `101 Switching Protocols` |
| 适合场景 | 普通 CRUD、结构化短结果 | **AI 聊天流式吐字**、进度推送 | 聊天室、协同编辑、高频双向互动 |

AI 对话是典型的“客户端发一次请求 → 服务端持续往回推字”，不需要双向通信，因此整个 LLM 生态几乎清一色采用 SSE，而不是更重的 WebSocket。

### 亲眼看懂 SSE 原始帧格式

SSE 没有任何神秘二进制编码，就是一条持续打开的 HTTP 响应流，服务端不断按**纯文本行**往外 flush：

```text
data: {"id":"chatcmpl-1","choices":[{"index":0,"delta":{"role":"assistant","content":""},"finish_reason":null}]}

data: {"id":"chatcmpl-1","choices":[{"index":0,"delta":{"content":"HTTP"},"finish_reason":null}]}

data: {"id":"chatcmpl-1","choices":[{"index":0,"delta":{"content":" 无状态"},"finish_reason":null}]}

data: {"id":"chatcmpl-1","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: {"id":"chatcmpl-1","choices":[],"usage":{"prompt_tokens":26,"completion_tokens":40,"total_tokens":66}}

data: [DONE]

```

拆解它的 4 条死规矩：

1. **事件前缀**：有效数据行都以 `data: ` 开头；
2. **帧边界**：事件与事件之间用**空行**（`\n\n`）分隔，读到空行忽略即可；
3. **非 JSON 结束哨兵**：OpenAI-compatible 协议约定流结束时发一行 `data: [DONE]`。**它不是合法 JSON**，必须先判等跳出循环，直接 `json.loads()` 会立刻报 `JSONDecodeError`；
4. **注释行（保活心跳）**：部分网关在模型首字等待较久时，会发以冒号开头的注释行（例如 `: keep-alive`）防止连接超时，解析时不是 `data: ` 开头的行直接跳过。

---

## 3. 流式与非流式 JSON 的 3 个关键差异

只要在请求体里加上 `"stream": true`，响应数据结构就会发生三处变化，几乎每个新手都会在这里踩至少一个坑：

| 对比项 | 非流式（`stream: false`） | 流式（`stream: true`） |
|---|---|---|
| 正文位置 | `choices[0]["message"]["content"]` | `choices[0]["delta"]["content"]`（增量片段，可能缺省或为 `None`） |
| `usage` 统计 | 默认返回 | **默认不返回**，必须额外传 `"stream_options": {"include_usage": true}` |
| `choices` 数组 | 至少有 1 项 | 末尾专门报 `usage` 的块常为**空数组 `[]`**，取值前必须先判空 |

> **为什么流式里要把所有 `delta.content` 拼起来留底？** 因为模型一边往屏幕吐字，你还要把完整回复拼成一条完整的 `assistant` 消息（`{"role": "assistant", "content": full_reply}`），才能塞进 `messages` 进行下一轮对话，后面也要落库存进 `chat_messages`。

---

## 4. 用 `httpx` 逐行读流：`client.stream()` + `iter_lines()`

上一篇用的 `client.post(...)` 会等服务端把整个响应体全部收完才返回，直接用它调流式接口会把“流”重新憋成“干等”。

流式读取必须改用上下文管理器 `client.stream(...)`：

```python
with client.stream("POST", f"{BASE_URL}/chat/completions", json=payload) as resp:
    if resp.is_error:
        resp.read()  # 流式模式默认没把错误正文读入内存，报错前先手动读出来
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")

    for line in resp.iter_lines():
        ...
```

- `client.stream(...)` 只要收到 HTTP 响应头就会立刻进入 `with` 块，不会等整个响应结束；
- `resp.iter_lines()` 是一个生成器，服务端每推过来一行文本就产出一次；
- 打印增量文本时用 `print(piece, end="", flush=True)`：不换行，且 `flush=True` 强制立刻冲刷终端缓冲区，避免 Python 等攒满一行才显示。

---

## 5. 最终版脚本（[practice/02_llm_stream_sse.py](../practice/02_llm_stream_sse.py)）

演进到最终的终端多轮交互版本，既能看到实时流式输出与上下文记忆，也能测量每轮的 **TTFT（首字延迟）**、**总耗时** 与 **Token 累加**，并在单轮请求失败时用 `messages.pop()` 保护对话配对。

> **演进提示**：下面保留本步独立脚本写法；到[笔记 32](32-openai官方SDK对照与异常类型边界.md)抽离 [practice/config.py](../practice/config.py) 后，磁盘上最新的 `02_llm_stream_sse.py` 已改为 `from config import API_KEY, BASE_URL, MODEL`。

```python
"""用 httpx 裸读 OpenAI-compatible 流式 SSE，实现终端多轮对话并记录 TTFT 与 token。"""

import json
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

# 加载项目根目录 .env 配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")


def stream_chat(
    client: httpx.Client,
    messages: list[dict[str, str]],
) -> tuple[str, str | None, dict | None, float | None, float]:
    """发一次流式请求，边打印正文边收集完整回复、结束原因、usage 和耗时。"""
    # 1. 组装请求体：开 stream，顺便要一份流尾 usage 用来对账
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 200,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    # 2. 初始化本轮收集状态和计时起点
    #    用 list 攒碎片最后 "".join(reply_parts)（O(n)），避免在循环里用 reply += piece 反复拷贝整串字符串
    reply_parts: list[str] = []
    finish_reason: str | None = None
    usage: dict | None = None
    ttft: float | None = None
    # time.perf_counter() 是单调高精度计时器（类似前端 performance.now()），不受系统校时回拨影响
    start = time.perf_counter()

    # 3. 建立流式连接，拿到响应头就立刻往下走，退出 with 自动关连接
    with client.stream("POST", f"{BASE_URL}/chat/completions", json=payload) as resp:
        # 流式模式默认没把响应体读进内存，报错前先 read() 才能读 resp.text，否则会抛 httpx.ResponseNotRead
        if resp.is_error:
            resp.read()
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")

        # 4. 逐行读 SSE 文本：可能是空行、": keep-alive" 保活注释、"data: {...}" 或 "data: [DONE]"
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "):
                continue

            # 用 removeprefix 精准剥掉开头的 "data: "，绝不用 lstrip("data: ")（lstrip 会把正文中同字符也误删）
            raw_data = line.removeprefix("data: ").strip()
            # "[DONE]" 是协议约定的纯文本结束哨兵、不是合法 JSON，必须先拦住再 loads，否则流尾必炸 JSONDecodeError
            if raw_data == "[DONE]":
                break

            # 正常会依次收到 4 种帧：
            #   首帧（没 content）：{"choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": null}], "usage": null}
            #   中间帧（增量正文）：{"choices": [{"index": 0, "delta": {"content": "好的"}, "finish_reason": null}], "usage": null}
            #   结束帧（停止原因）：{"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}], "usage": null}
            #   统计帧（空 choices）：{"choices": [], "usage": {"prompt_tokens": 33, "completion_tokens": 33, "total_tokens": 66}}
            chunk = json.loads(raw_data)

            # 必须先收 usage，再判空 choices：最后那帧统计帧的 choices 是 []，写反了会被 continue 跳过导致 usage 永远为 None
            if chunk.get("usage"):
                usage = chunk["usage"]

            choices = chunk.get("choices") or []
            if not choices:
                continue

            choice = choices[0]
            if choice.get("finish_reason") is not None:
                finish_reason = choice["finish_reason"]

            # 首帧和结束帧的 delta 没有 content 键，必须用 .get() 防 KeyError
            delta = choice.get("delta") or {}
            piece = delta.get("content")
            if piece:
                reply_parts.append(piece)
                # 只在第一次收到非空正文片段时记下首字延迟（TTFT）
                if ttft is None:
                    ttft = time.perf_counter() - start
                # 不换行 + flush=True 立刻冲刷终端缓冲区，避免 Python 行缓冲憋到流尾才一次性打印
                print(piece, end="", flush=True)

    # 5. 流结束后补换行并算整轮总耗时
    print()
    total_sec = time.perf_counter() - start
    return "".join(reply_parts), finish_reason, usage, ttft, total_sec


def main() -> None:
    """启动终端多轮聊天，验证上下文拼接、流式输出和耗时统计。"""
    # 1. 启动前检查必填环境变量
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    # 2. 准备鉴权头和多轮对话历史（从 system 提示词起步，每轮成功后往末尾追加）
    headers = {"Authorization": f"Bearer {API_KEY}"}
    messages: list[dict[str, str]] = [
        {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"}
    ]

    # 3. 复用同一个连接池，循环读用户输入并调流式接口
    with httpx.Client(headers=headers, timeout=60.0) as client:
        while True:
            question = input("\n你：").strip()
            if question == "":
                continue
            if question.lower() in {"quit", "exit"}:
                break

            messages.append({"role": "user", "content": question})
            # try 只精准包外部请求；失败时 messages.pop()（同 JS arr.pop() 弹末尾）刚好弹掉刚追加的这条 user，
            # 防止下一轮出现两条连续 user 破坏对话配对
            try:
                (reply, reason, usage, ttft, total_sec) = stream_chat(client, messages)
            except (httpx.HTTPError, RuntimeError) as exc:
                print(f"请求失败：{exc}")
                messages.pop()
                continue

            # 4. 本轮成功后把模型回复拼进历史，供下一轮当上下文重发，并打印统计
            messages.append({"role": "assistant", "content": reply})
            print(f"TTFT: {ttft:.2f}s" if ttft is not None else "TTFT: N/A")
            print(f"总耗时: {total_sec:.2f}s")
            print(f"finish_reason: {reason}")
            print(f"usage: {usage}")


if __name__ == "__main__":
    main()
```

---

## 6. 实测观察与最容易踩的 6 个坑

用 `02_llm_stream_sse.py` 实测连续三轮对话，有四个直观的真实现象：

1. **首帧 `delta` 没有 `content` 键**：实际抓到的第 1 帧是 `{"delta":{"role":"assistant"},"finish_reason":null}`，如果写 `delta["content"]` 第一帧就会直接 `KeyError`，必须用 `.get("content")`。
2. **`prompt_tokens` 精准滚雪球**：连续三轮输入从 `18 → 35 → 68` 逐步叠加（旧输入 + 旧回复 + 新问题 + 对话模板控制符）。
3. **TTFT 占了大头，后续流式极快**：实测首字延迟约 `1.60s～2.10s`，但整段回复流式吐完只多花约 `0.4s`，直观体现了 Prefill 等待与 Decode 逐字输出的体感差距。
4. **为什么前缀相同但 `cached_tokens` 仍是 `0`？**：绝大多数推理服务对 Prompt Caching 有**最小前缀长度门槛**（常见 64～1024 tokens 起步，视供应商而定），几十个 token 的超短对话不会触发缓存。

### 坑 1：直接对 `data: [DONE]` 做 `json.loads()`

SSE 结束标志 `data: [DONE]` 是纯文本哨兵，不是合法 JSON。必须先判断再反序列化，否则每轮流式结束都会在最后一行炸 `JSONDecodeError`：

```python
# ❌ 直接反序列化导致流尾必炸 JSONDecodeError
chunk = json.loads(raw_data)

# ✅ 先识别结束哨兵再解析 JSON
if raw_data == "[DONE]":
    break
chunk = json.loads(raw_data)
```

### 坑 2：忘记判空 `choices` 或把 `usage` 收得太靠后

开启 `stream_options={"include_usage": True}` 后，上游往往在最后多推一帧专门汇报 `usage` 的统计帧，而且这一帧里的 `"choices"` 是空列表 `[]`。

```python
# ❌ 先判空 choices 再收 usage，流尾统计帧会被 continue 直接跳过，usage 永远为 None
if not chunk.get("choices"):
    continue
if chunk.get("usage"):
    usage = chunk["usage"]

# ✅ 先收 usage，再判空 choices
if chunk.get("usage"):
    usage = chunk["usage"]
choices = chunk.get("choices") or []
if not choices:
    continue
```

### 坑 3：流式报错时直接读 `resp.text` 触发 `ResponseNotRead`

在 `client.stream()` 上下文里，响应体是按需逐块读取的。如果上游直接返回 `400` / `401` / `429`，还没读体就直接访问 `resp.text` 会抛出 `httpx.ResponseNotRead`：

```python
# ❌ 流式响应未读取前直接访问 .text 会抛 httpx.ResponseNotRead
if resp.status_code >= 400:
    raise RuntimeError(resp.text)

# ✅ 先 resp.read() 把错误正文读入内存，再访问 resp.text
if resp.status_code >= 400:
    resp.read()
    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")
```

### 坑 4：终端看着像“卡住然后一次性蹦出来”

`print(piece, end="")` 默认带行缓冲——在遇到换行符 `\n` 之前，Python 会一直把增量文字憋在标准输出缓冲区里，直到最后 `print()` 才整段吐出来。实时打字机效果必须加 `flush=True`：

```python
# ❌ 缺 flush=True，看不出逐字流式效果
print(piece, end="")

# ✅ 每次收到片段立刻刷新终端缓冲区
print(piece, end="", flush=True)
```

### 坑 5：多异常捕获写成 `except A or B:`

Python 里 `A or B` 是布尔短路表达式，计算结果永远是第一个真值类 `A`，后面的 `B` 会被静默忽略、根本捕获不到：

```python
# ❌ 错误：or 短路求值等价于只捕获 httpx.HTTPError，RuntimeError 直接漏掉崩溃
except httpx.HTTPError or RuntimeError as exc:

# ✅ 正确：多异常必须写成元组
except (httpx.HTTPError, RuntimeError) as exc:
```

### 坑 6：`try` 包得过宽导致 `messages.pop()` 误删历史消息

失败回滚 `messages.pop()` 的前提是“刚刚 `append` 进去的那条 `user` 消息调用失败了”。如果把读取用户输入或非调用逻辑也包进同一个 `try` 块，异常发生时可能会把上一轮已经成功的 `assistant` 消息错弹出去，破坏 `user` / `assistant` 交替配对：

```python
# ✅ 先追入本轮 user 消息，try 只精准包住外部流式调用
messages.append({"role": "user", "content": user_input})
try:
    reply, ... = stream_chat(client, messages)
except (httpx.HTTPError, RuntimeError) as exc:
    messages.pop()  # 仅弹出刚才失败的这条 user 消息
    continue
```

---

## 7. 30 秒速查 Q&A

### Q1：多轮对话聊了 10 轮，为什么输入 token 账单不是线性涨 10 倍，而是越聊越贵？

LLM HTTP 接口完全无状态，每轮都要把前面全部历史重新当 `prompt_tokens` 重发一遍，总输入量按 `1 + 2 + ... + N` 呈梯形平方级累加。

### Q2：开启了 `stream=True` 和 `include_usage=True`，为什么代码里拿到的 `usage` 还是 `None`？

绝大多数兼容网关会在流尾单独发一帧 `choices: []` 的统计帧。如果先写 `if not choices: continue` 再读 `chunk.get("usage")`，统计帧会被直接跳过，必须先收 `usage` 再判空 `choices`。

### Q3：流式请求拿到 `401`/`429` 时，为什么直接打印 `resp.text` 会报 `httpx.ResponseNotRead`？

`client.stream()` 只读了响应头、默认不把响应体加载进内存，报错分支必须先调一次 `resp.read()` 再访问 `resp.text`。

### Q4：多异常捕获为什么不能写成 `except A or B:`？

Python 里 `A or B` 会做布尔短路求值，结果永远只是第一个类 `A`，后面的 `B` 会彻底漏抓；多个异常必须写成元组 `except (A, B) as exc:`。
