# Memory v2 · 32：`openai` 官方 SDK 对照与异常/类型边界

最近更新：2026-12-07

前两篇已经用 `httpx` 亲手裸调了普通对话和 SSE 流式协议，现在用官方 `openai` Python SDK 重写一遍相同逻辑。

先装显式依赖：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv add openai
```

写这一步的核心目的不是背新 API，而是亲眼看清：**SDK 底层到底帮我们包掉了什么，又有哪些边界它不会替你兜底**。

---

## 1. `httpx` 裸调 vs 官方 `openai` SDK

`openai` SDK 底层用的其实就是 `httpx`，它主要替我们省掉了 5 类重复样板活：

| 维度 | `httpx` 裸调 | `openai` 官方 SDK |
|---|---|---|
| 连接与鉴权 | 手拼 `BASE_URL + /chat/completions` 与 `Authorization` 头 | `OpenAI(base_url=..., api_key=..., timeout=60.0)` 一次配好 |
| 自动重试 | 自己写循环和退避逻辑 | 内置指数退避重试（默认 `max_retries=2`，仅重试网络/超时/429/5xx） |
| 响应数据结构 | 裸 `dict`，靠字符串键取值 | 强类型 **Pydantic 模型**，直接属性访问（如 `resp.usage.prompt_tokens`） |
| 流式 SSE 解析 | 自己 `iter_lines()` 过滤空行、`data:` 和 `[DONE]` | 内部吃掉帧解析，`for chunk in stream:` 直接吐出 `ChatCompletionChunk` |
| 错误分类 | 统一 `httpx.HTTPStatusError` | 按 HTTP 状态和网络层拆成细粒度异常类（如 `NotFoundError`、`RateLimitError`） |

---

## 2. 异常体系分层：`APIError` 不一定有 `.status_code`

把 `model` 临时改成不存在的 `"not-a-real-model"` 实测，SDK 会把服务端返回的 `404` 精准映射成 `NotFoundError`，且 `exc.status_code == 404`。

但写 `except APIError as exc:` 时要看清它的两支继承树：

```text
APIError（所有 SDK 错误总父类）
├── APIStatusError（拿到服务端 HTTP 响应，有 .status_code）
│   ├── BadRequestError      (400)
│   ├── AuthenticationError  (401)
│   ├── NotFoundError        (404)
│   ├── RateLimitError       (429)
│   └── InternalServerError  (5xx)
└── APIConnectionError（还没拿到 HTTP 响应，没有 .status_code）
    └── APITimeoutError（请求超时）
```

> **经典二次崩溃坑**：如果直接写 `except APIError as exc: print(exc.status_code)`，遇到 404/429 时看着正常，一旦遇到断网或超时（`APIConnectionError` / `APITimeoutError`）就会在 `except` 里立刻再抛 `AttributeError`。读状态码前先判 `isinstance(exc, APIStatusError)`。

---

## 3. 静态类型踩坑：为什么 `stream` 莫名其妙退化成 `Any`？

写流式代码时很容易遇到一个困惑：明明传了 `stream=True`，编辑器悬停 `stream` 显示的类型却不是 `Stream[ChatCompletionChunk]`，而是 `Any`。

原因不在 `stream=True`，而在 `messages` 的参数注解。有 TypeScript 经验的话，直接套 **TS 函数重载**就能秒懂。

`client.chat.completions.create` 在源码里定义了 3 个 `@overload` 重载（对应 TS 的多组函数签名）：

- `stream: Literal[False] | Omit` → 返回 `ChatCompletion`
- `stream: Literal[True]` → 返回 `Stream[ChatCompletionChunk]`
- `stream: bool` → 返回 `ChatCompletion | Stream[ChatCompletionChunk]`

这 3 个重载对 `messages` 的要求全是严格的 `Iterable[ChatCompletionMessageParam]`（类似 TS 的联合字面量数组 `Array<{ role: 'system' | 'user' | 'assistant'; content: string }>`）。

如果你把变量标成宽泛的 `list[dict[str, str]]`（就像 TS 里写了 `Array<Record<string, string>>`），类型检查器发现 `role: string` 缩不进字面量联合类型，**3 个重载全部匹配失败**，最终只能把返回值兜底退化成 `Any`。

把注解换成 SDK 提供的类型后，重载立刻命中，`stream` 和 `chunk` 都会恢复完整补全：

```python
from openai.types.chat import ChatCompletionMessageParam

messages: list[ChatCompletionMessageParam] = [
    {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"},
]
```

---

## 4. 哪些坑 SDK 不会替你省？

换了 SDK 之后，协议本身的边界一个都没消失：

1. **流尾 `usage` 照样要显式申请**：不传 `stream_options={"include_usage": True}`，流式响应里 `chunk.usage` 依然全程是 `None`。
2. **流尾统计帧的 `chunk.choices` 依然可能是空列表 `[]`**：循环里照样要**先收 `chunk.usage`，再判空 `chunk.choices`**，最后再读 `choices[0]`。
3. **别把对象判空写成 `choice.delta or {}`**：在裸字典写法里 `or {}` 很顺手，但在 SDK 的 Pydantic 对象里，一旦 `choice.delta` 是 `None`，兜底成空字典 `{}` 后再取 `delta.content` 反而会炸 `AttributeError`。应该直接写 `choice.delta.content if choice.delta else None`。

---

## 5. 最终版对照脚本（[practice/03_llm_openai_sdk.py](../practice/03_llm_openai_sdk.py)）

这一步同时把三个练习脚本共用的 `.env` 读取抽到了 [practice/config.py](../practice/config.py)，`01`、`02`、`03` 统一复用。

```python
"""用官方 openai SDK 重写非流式与流式多轮对话，对照裸 httpx 的封装边界。"""

import time

from config import API_KEY, BASE_URL, MODEL
from openai import APIError, APIStatusError, OpenAI
from openai.types import CompletionUsage
from openai.types.chat import ChatCompletionMessageParam


def chat_once(client: OpenAI, prompt: str) -> None:
    """发起一次非流式调用，观察 SDK 返回的强类型 Pydantic 对象。"""
    # 1. 组装带严格类型的消息列表（必须标 ChatCompletionMessageParam，写 list[dict[str, str]] 会让重载退化成 Any）
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"},
        {"role": "user", "content": prompt},
    ]
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=200,
    )

    # 2. SDK 返回的是强类型 Pydantic 对象，直接用点号访问属性（告别裸 dict 的 ["choices"][0]）
    print(f"实际服务模型：{resp.model}")
    print(f"回复正文：{resp.choices[0].message.content}")
    print(f"结束原因：{resp.choices[0].finish_reason}")
    # 部分兼容网关或异常响应下 usage 可能为 None，访问子属性前必须先判空
    if resp.usage is not None:
        print(
            f"输入 tokens 消耗：{resp.usage.prompt_tokens}, "
            f"输出 tokens 消耗：{resp.usage.completion_tokens}"
        )


def stream_chat(
    client: OpenAI,
    messages: list[ChatCompletionMessageParam],
) -> tuple[str, str | None, CompletionUsage | None, float | None, float]:
    """发起一次流式调用，边打印正文边收集回复、结束原因、usage 与耗时。"""
    # 1. 初始化收集状态与单调计时起点（list 收集碎片最后 join，避免循环里字符串 += 反复拷贝）
    reply_parts: list[str] = []
    finish_reason: str | None = None
    usage: CompletionUsage | None = None
    ttft: float | None = None
    start = time.perf_counter()

    # 2. 用 with 托管流式上下文：即使中途 break 或抛异常，也能确保底层 HTTP 流连接立刻关闭不泄漏
    #    必须显式传 stream_options={"include_usage": True}，否则流式响应里 chunk.usage 全程为 None
    with client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=200,
        stream=True,
        stream_options={"include_usage": True},
    ) as stream:
        for chunk in stream:
            # 必须先收 usage 再判空 choices：流尾统计帧的 choices 是 []，写反了会被 continue 跳过
            if chunk.usage:
                usage = chunk.usage

            choices = chunk.choices or []
            if not choices:
                continue

            choice = choices[0]
            if choice.finish_reason is not None:
                finish_reason = choice.finish_reason

            # choice.delta 是 Pydantic 对象（可能为 None），绝不能照搬裸字典写 (choice.delta or {}).content，
            # 否则 None 兜底成 {} 后取 .content 会直接炸 AttributeError
            piece = choice.delta.content if choice.delta else None
            if piece:
                reply_parts.append(piece)
                # 只在首次收到非空正文片段时记下首字延迟（TTFT）
                if ttft is None:
                    ttft = time.perf_counter() - start
                # 不换行 + 立刻刷缓冲区，终端才能逐字蹦出来
                print(piece, end="", flush=True)

    # 3. 输出收尾换行并返回汇总结果
    print()
    total_sec = time.perf_counter() - start
    return "".join(reply_parts), finish_reason, usage, ttft, total_sec


def main() -> None:
    """依次运行一次非流式调用与终端多轮流式对话，并演示异常分层捕获。"""
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"},
    ]

    # OpenAI 客户端底层封装了 httpx 连接池，且默认内置 max_retries=2（仅自动重试网络/超时/429/5xx）
    with OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:
        # 1. 先验证非流式单轮调用
        chat_once(client, "请详细介绍一下你自己")

        # 2. 再进入多轮流式交互循环
        while True:
            question = input("\n你：").strip()
            if question == "":
                continue
            if question.lower() in {"quit", "exit"}:
                break

            messages.append({"role": "user", "content": question})
            # try 只包外部请求：失败时弹出刚塞入的 user，保持 user/assistant 交替配对
            try:
                reply, reason, usage, ttft, total_sec = stream_chat(client, messages)
            except APIError as exc:
                print(f"请求失败：{exc}")
                print(type(exc).__name__)
                # 只有拿到 HTTP 响应的 APIStatusError 才有 status_code；
                # 断网/超时属于 APIConnectionError，直接读 exc.status_code 会二次崩溃抛 AttributeError
                if isinstance(exc, APIStatusError):
                    print(exc.status_code)
                messages.pop()
                continue

            # 3. 本轮成功后拼回历史并打印统计
            messages.append({"role": "assistant", "content": reply})
            print(f"TTFT: {ttft:.2f}s" if ttft is not None else "TTFT: N/A")
            print(f"总耗时: {total_sec:.2f}s")
            print(f"结束原因：{reason}")
            if usage is not None:
                print(
                    f"输入 tokens 消耗：{usage.prompt_tokens}, "
                    f"输出 tokens 消耗：{usage.completion_tokens}"
                )


if __name__ == "__main__":
    main()
```

---

## 6. 30 秒速查 Q&A

### Q1：捕获 `except APIError as exc:` 时，为什么不能直接读 `exc.status_code`？

`APIError` 分两支：拿到 HTTP 响应的 `APIStatusError` 才有 `.status_code`；断网或超时抛的是 `APIConnectionError` / `APITimeoutError`，直接访问 `.status_code` 会立刻二次崩溃报 `AttributeError`。

### Q2：传了 `stream=True`，为什么编辑器把 `stream` 的类型推成了 `Any`？

`create()` 的 3 个 `@overload` 都要求 `messages` 符合 `Iterable[ChatCompletionMessageParam]`。写成宽泛的 `list[dict[str, str]]` 会导致重载全部失配、返回值退化成 `Any`。

### Q3：换了官方 `openai` SDK，为什么流式代码里还是不能写 `(choice.delta or {}).content`？

SDK 返回的是 Pydantic 模型对象而不是普通 `dict`；如果 `choice.delta` 为 `None`，`or {}` 会把它兜底成空字典，再取 `.content` 反而会炸 `AttributeError`，应写 `choice.delta.content if choice.delta else None`。

### Q4：用了官方 SDK 后，流式响应就能自动带上 `usage` 吗？

不能。协议本身的规则不会因为换了 SDK 就消失，依然必须显式传 `stream_options={"include_usage": True}`，并在循环里先收 `chunk.usage` 再判空 `chunk.choices`。
