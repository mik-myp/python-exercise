# Memory v2 · 45：显式 Context Budget 与长对话历史裁剪

最近更新：2026-12-09

前面 [笔记 44](44-Transformer、Embedding与Self-Attention直觉原理.md) 讲透了上下文过长的三大代价：计算量平方级暴涨、账单飙升、100% 注意力被旧废话稀释。但在此之前，[app/routers/chat.py](../app/routers/chat.py) 里的同步和流式发消息接口都是把数据库里的 `history` 全量捞出、一字不漏塞给模型。

本步新增纯逻辑模块 [app/services/context.py](../app/services/context.py)，为两条聊天路径加上显式 **Context Budget（上下文预算）** 切分、倒序保最新历史裁剪与超长输入门口 `422` 拦截。

---

## 1. 核心原理：拿极小具体数据逐步手算一遍

整个裁剪模块只干两件事：**先估算每条消息占多少 token → 再按预算倒序装入最新历史**。

### 1.1 文本估算规则与 3 条手算样例

我们不引入外部重分词库，用一条“零依赖、偏保守”的字符估算规则：

- **ASCII 字符（英文、数字、符号、空格）**：每个算 `1 / 3` token；
- **非 ASCII 字符（汉字、中文标点等）**：每个算 `1.5` token；
- 统计完合并计算后用 `math.ceil()` 向上取整（空串返回 `0`）；
- 每条消息额外加 **`4` tokens**（对应对话模板 `<|im_start|>role...<|im_end|>` 包装开销）。

拿 3 个具体输入手算验证：

1. `""` → **`0`**
2. `"hello!"`（6 个 ASCII）→ `6 × 1 / 3 = 2.0` → 向上取整 **`2`**
3. `"你好ab"`（2 个中文 + 2 个 ASCII）→ `2 × 1.5 + 2 × 1 / 3 = 3.66...` → 向上取整 **`4`**

### 1.2 上下文预算怎么切？3 个场景逐步推演

不要等到撞上模型 128K 的物理窗口才被动报错，而是在业务层显式划清 5 块预算账本：

```text
整次请求总预算（默认 4000 tokens）
  ├── 1. 预留给模型输出（DEFAULT_OUTPUT_RESERVE_TOKENS = 1000，对齐 llm.py 的 max_tokens）
  ├── 2. 额外固定预留（同步聊天带 3 个工具 schema，预留 600；流式不带工具为 0）
  ├── 3. System Prompt 占用（绝不可裁，固定放最前保 KV Cache 前缀命中）
  ├── 4. 本轮用户输入占用（绝不可裁）
  ├── 5. 请求末尾固定余量（2 tokens，对应助手回复起手标记）
  └── 剩余预算 history_budget → 全部分给历史对话（装不下就从最早一轮丢弃）
```

假设每条 2 汉字消息占 `2 × 1.5 + 4 = 7` tokens，传入以下固定假数据：
- `system_prompt = "你好"`（占 **7**）
- `user_content = "继续"`（占 **7**）
- `history_messages`（按旧 → 新排列，共 4 条，各占 **7**）：
  - `[0] user: "一问"`
  - `[1] assistant: "一答"`
  - `[2] user: "二问"`
  - `[3] assistant: "二答"`
- `output_reserve_tokens = 15`，`extra_reserve_tokens = 0`

#### 场景 A：总预算 `50`（正常倒序裁剪）

1. 先算绝对不能裁的固定开销：`15 + 0 + 7 + 7 + 2 = 31`；
2. 算出剩余历史预算：`history_budget = 50 - 31 = 19`；
3. **倒着**遍历 `history_messages`（从最新的 `[3]` 往最旧的 `[0]` 装）：
   - `[3] "二答"`（7）`<= 19` → 收进 `kept`，剩 `12`；
   - `[2] "二问"`（7）`<= 12` → 收进 `kept`，剩 `5`；
   - `[1] "一答"`（7）`> 5` → **装不下，立刻 `break` 停下！**（绝不跳过它去装更早的 `[0]`）；
4. 把倒序收集的 `kept`（`["二答", "二问"]`）翻回正序 → `["二问", "二答"]`；
5. 最终返回：`[system("你好"), user("二问"), assistant("二答"), user("继续")]`，被裁条数 `dropped = 4 - 2 = 2`。

#### 场景 B：总预算 `55`（引出“孤儿 `assistant`”边界）

1. 固定开销仍是 `31`，剩余历史预算涨到：`55 - 31 = 24`；
2. 倒序装历史时，刚好能装下 3 条（`7 × 3 = 21 <= 24`）：`二答`、`二问`、`一答`；而 `[0] "一问"` 装不下被裁掉；
3. 翻回正序后，`kept` 变成了 **`[assistant("一答"), user("二问"), assistant("二答")]`**——`"一问"` 没了，它的回答 `"一答"` 却孤零零紧跟在 `system` 后面；
4. 语义没头没尾，且很多严格网关遇到 `system` 后紧跟 `assistant` 会直接报 `400` 拒收。因此必须在翻回正序后加一步清理：**只要 `kept` 非空且开头 `kept[0]["role"] != "user"`，就从头部弹掉**！清理后返回 `[system, 二问, 二答, 继续]`，`dropped = 2`。

#### 场景 C：总预算 `20`（超长输入门口直接拦截）

1. 剩余历史预算 `20 - 31 = -11 < 0`；
2. 说明哪怕一条历史都不带，光当前这一轮输入就已经超预算了，直接抛出 `ContextBudgetExceededError`；
3. 路由层在调模型之前捕获并返回 `422`，零上游调用、零账单、零脏消息。

---

## 2. 纯逻辑模块：`app/services/context.py`

将估算与裁剪抽成零数据库、零网络依赖的纯函数模块，同步和流式两条路由共同复用，单元测试也能毫秒级覆盖全部边界（完整代码见 [app/services/context.py](../app/services/context.py)）：

```python
import math
from openai.types.chat import ChatCompletionMessageParam


DEFAULT_MAX_CONTEXT_TOKENS = 4000  # 默认最大上下文

DEFAULT_OUTPUT_RESERVE_TOKENS = 1000  # 默认模型输出的 max_tokens

DEFAULT_TOOL_RESERVE_TOKENS = 600  # 默认工具输出的 tokens


class ContextBudgetExceededError(ValueError):
    pass


def estimate_text_tokens(text: str) -> int:
    """保守估算一段文本占用的 token 数，空串返回 0。"""

    ascii_chars = [
        t for t in text if t.isascii()
    ]  # ASCII 字符（英文、数字、符号、空格）：按 1/3 token/字符 估算

    non_ascii_chars = [
        t for t in text if not t.isascii()
    ]  # 非 ASCII 字符（汉字、中文标点等）：按 1.5 tokens/字 估算

    return math.ceil(len(ascii_chars) * 1 / 3 + len(non_ascii_chars) * 1.5)


def estimate_message_tokens(message: dict) -> int:
    return (
        estimate_text_tokens(message.get("content") or "") + 4
    )  # 每条消息额外加 4 tokens


def build_chat_messages_with_budget(
    system_prompt: str,
    history_messages: list[ChatCompletionMessageParam],
    user_content: str,
    max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS,
    output_reserve_tokens: int = DEFAULT_OUTPUT_RESERVE_TOKENS,
    extra_reserve_tokens: int = 0,
) -> tuple[list[ChatCompletionMessageParam], int]:
    """按上下文预算倒序保留最新历史，返回 (最终消息列表, 被裁掉的历史条数)。"""

    # 1. 构建 system 和 user 消息
    system_msg = {"role": "system", "content": system_prompt}

    user_msg = {"role": "user", "content": user_content}

    # 2. 绝对不能裁的固定开销：模型最大输出 tokens + 额外预留的 tokens（比如工具等等）+ 系统提示词 tokens + 用户发送的最新消息 tokens + 请求末尾固定余量 2 tokens
    fixed_tokens = (
        output_reserve_tokens
        + extra_reserve_tokens
        + estimate_message_tokens(system_msg)
        + estimate_message_tokens(user_msg)
        + 2
    )
    # 3. 历史消息所能支配的 tokens：最大上下文 tokens - 绝对不能裁的固定开销
    history_budget = max_context_tokens - fixed_tokens

    # 4. 如果历史消息所能支配的 tokens 小于 0 了，说明超过了上下文预算
    if history_budget < 0:
        raise ContextBudgetExceededError("消息内容过长，超出上下文预算")

    # 5. 倒着遍历 history_messages，优先装最近的历史消息，装不进去就舍弃，装的同时更新历史消息所能支配的 tokens

    kept: list[ChatCompletionMessageParam] = []

    for msg in reversed(history_messages):
        cur_msg_tokens = estimate_message_tokens(msg)
        if cur_msg_tokens <= history_budget:
            kept.append(msg)
            history_budget -= cur_msg_tokens
        else:
            break

    # 6. 将倒序收集的 kept 进行翻转回正序
    kept.reverse()

    # 7. 额外的处理，防止出现孤儿的情况，导致语义上无头无尾
    #    例如：经过以上操作处理后的 kept: [('system', '你好'), ('assistant', '一答'), ('user', '二问'), ('assistant', '二答'), ('user', '继续')]
    #         "一问" 因为装不下被裁掉了，但它的回答 ('assistant', '一答') 却孤零零留在了 system 后面
    #         因此在 kept.reverse() 之后、最终 return 之前，加一个极简 while 循环：只要 kept 不为空，且 kept[0]["role"] != "user"，就把头部这条孤儿弹掉
    while kept and kept[0]["role"] != "user":
        # list.pop() 不传参数时（和 JS 的 arr.pop() 一样），弹的是数组最末尾，不是开头！
        # 传入下标 0，才等价于 JS 的 arr.shift()，从头部弹掉
        kept.pop(0)

    # 7. 拼接最终列表并返回：[system, *kept, user]
    return (
        [system_msg, *kept, user_msg],
        len(history_messages) - len(kept),
    )
```

---

## 3. 接入 `app/prompts.py` 与 `app/routers/chat.py`

### 3.1 统一管理流式系统提示词

流式接口当前不挂载 `CHAT_TOOLS`，如果直接复用 `CHAT_SYSTEM_PROMPT`（里面写了“需要查书架时调用对应工具”），模型可能会在无工具可用的情况下编造书架数据。因此在 [app/prompts.py](../app/prompts.py) 中单独收口为 `STREAM_CHAT_SYSTEM_PROMPT`：

```python
# ... CHAT_SYSTEM_PROMPT 定义略
# 流式聊天目前不传 tools，不能复用“可查书架”提示词，避免模型无工具时瞎编数据
STREAM_CHAT_SYSTEM_PROMPT = "你是一个简洁的阅读助手，用中文回答。"
```

### 3.2 同步与流式双路由接入预算裁剪（增量节选）

完整代码见 [app/routers/chat.py](../app/routers/chat.py)。两条路径都在**调用外部模型（以及推流发出响应头）之前**完成裁剪和超限拦截：

```python
# 同步接口 create_messages：携带 3 个只读工具，额外传入 DEFAULT_TOOL_RESERVE_TOKENS（600）给工具定义与结果留预算
try:
    messages, _ = build_chat_messages_with_budget(
        system_prompt=CHAT_SYSTEM_PROMPT,
        history_messages=history_messages,
        user_content=data.content,
        extra_reserve_tokens=DEFAULT_TOOL_RESERVE_TOKENS,
    )
except ContextBudgetExceededError as exc:
    # 本轮输入本身超预算时，直接在调模型前返 422（零上游调用、零账单、零脏消息）
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(exc),
    )

# 流式接口 create_stream_messages：在进入 event_generator() 之前拦截，确保失败返回标准 422 JSON（不发 SSE 头）
try:
    messages, _ = build_chat_messages_with_budget(
        system_prompt=STREAM_CHAT_SYSTEM_PROMPT,
        history_messages=history_messages,
        user_content=data.content,
    )
except ContextBudgetExceededError as exc:
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(exc),
    )
```

---

## 4. 实战踩坑详析

### 4.1 `kept.pop()` 漏写下标 `0`，循环把有效历史从尾巴全掏空

**现象**：用 `预算 55` 测试孤儿保护时，预期保留 `['二问', '二答']`（`dropped: 2`），结果却把整段历史清空成了 `[]`（`dropped: 4`）。

```python
# ❌ list.pop() 不传参数默认弹末尾（等价于 JS 的 arr.pop()），头部孤儿永远留在第 0 位
while kept and kept[0]["role"] != "user":
    kept.pop()

# ✅ 传入下标 0 才从头部弹出（等价于 JS 的 arr.shift()）
while kept and kept[0]["role"] != "user":
    kept.pop(0)
```

**逐步看清那 3 轮循环发生了什么**（原本 `kept = [一答(assistant), 二问(user), 二答(assistant)]`）：
1. 第 1 轮：检查开头 `kept[0]` 是 `一答`（不是 `user`）→ `kept.pop()` 却把**尾巴 `二答`**删掉了！开头还是 `一答`；
2. 第 2 轮：检查开头 `kept[0]` 还是 `一答` → `kept.pop()` 又把**尾巴 `二问`**删掉了！开头还是 `一答`；
3. 第 3 轮：检查开头 `kept[0]` 还是 `一答` → `kept.pop()` 终于把最后剩下的 `一答` 删掉，整段历史被清零成 `[]`。

### 4.2 IDE 自动补全把自定义异常错写成内置 `ConnectionAbortedError`

**现象**：输入 `raise Con...` 时回车自动补全成 Python 内置的 `ConnectionAbortedError`。

```python
# ❌ 抛错类型不对，路由层 except ContextBudgetExceededError 会直接漏抓并变成 500 崩溃
if history_budget < 0:
    raise ConnectionAbortedError("消息内容过长，超出上下文预算")

# ✅ 抛出模块自定义的 ContextBudgetExceededError
if history_budget < 0:
    raise ContextBudgetExceededError("消息内容过长，超出上下文预算")
```

**根因**：拼错成任意内置异常都不会触发语法报错，如果没有专门写一条“验证捕获自定义异常类型”的测试，就会一路漏到线上炸 `500`。

### 4.3 循环累加 `1 / 3` 的浮点微小漂移

**现象**：初版在 `for` 循环里逐字符执行 `tokens += 1 / 3`，33 个 `"a"` 累加结果因 IEEE 754 浮点精度变成 `11.000000000000002`，经 `math.ceil()` 多算成 `12`（和前端 `0.1 + 0.2 !== 0.3` 同源）。

```python
# ❌ 逐字符浮点累加会累积精度误差
for t in text:
    tokens += 1 / 3 if t.isascii() else 1.5

# ✅ 先用整数统计个数，最后只做一次乘除并向上取整
ascii_chars = [t for t in text if t.isascii()]
non_ascii_chars = [t for t in text if not t.isascii()]
return math.ceil(len(ascii_chars) * 1 / 3 + len(non_ascii_chars) * 1.5)
```

---

## 5. 设计权衡与工程原则

### 5.1 为什么用保守字符估算，而不直接引入 `tiktoken`？

OpenAI、DeepSeek、Qwen、Claude 各自词表不同，`tiktoken` 只精确对应 OpenAI 自家词表。

防爆窗裁剪属于防御性预算边界，不需要精确到个位数，真正需要的是**零额外依赖、毫秒级计算、宁可略保守多估一点也绝不低估**。

### 5.2 为什么先做“滑动窗口裁剪”，不做“历史摘要”？

滑动窗口 100% 确定性、零额外模型费用与延迟，也不会引入二次摘要幻觉。

让模型总结早期历史不仅每次多花一次 LLM 调用，还容易把关键书名、数字细节概括丢掉，更适合后续结合长期记忆按需引入。

### 5.3 KV Cache 友好的前缀稳定布局

拼出的消息列表永远把**静态不变的 `system_prompt` 放第一位**，绝不把当前时间戳、随机 ID 等每次变化的动态内容塞在 `system_prompt` 开头。

只有前缀一字不差，服务端的 Prefix Cache（KV Cache 前缀复用）才能稳定命中，既省钱又提速。

---

## 6. 30 秒速查 Q&A

### Q1：上下文预算怎么分？哪些绝对不能裁？

总预算先扣掉 `输出预留 + 工具预留 + system_prompt + 本轮用户输入 + 2`，剩下的才分给历史；如果扣完 `< 0`，说明本轮输入自己就超了，直接在调模型前返 `422`。

### Q2：倒序裁剪历史时，遇到一条超长旧消息能跳过它去装更早的短消息吗？

绝对不行，必须立刻 `break`，否则对话时间线和语义会出现断层。

### Q3：为什么翻回正序后要加 `while kept and kept[0]["role"] != "user": kept.pop(0)`？

防止刚好把 `user` 裁掉、留下孤零零的 `assistant` 紧跟在 `system` 后面（语义断头且部分严格网关报 `400`）；必须传下标 `0` 弹头部，写 `pop()` 会从尾巴把有效历史全掏空。

### Q4：为什么同步和流式接口不能共用同一个 `CHAT_SYSTEM_PROMPT`？

同步接口传了 `CHAT_TOOLS`，流式接口未传工具；如果流式提示词告诉模型“可以查书架”，模型在没工具的情况下容易凭空编造数据。
