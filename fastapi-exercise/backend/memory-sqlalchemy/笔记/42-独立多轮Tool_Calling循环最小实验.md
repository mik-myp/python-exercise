# Memory v2 · 42：独立多轮 Tool Calling 循环最小实验

最近更新：2026-12-08

理解完 [笔记 41](41-Tool_Calling底层原理、协议字段与工程红线.md) 的协议字段与工程红线后，在正式接入 FastAPI 和 PostgreSQL 之前，先在 `practice/` 下写一个脱离业务库的独立脚本 [05_tool_calling_loop.py](../practice/05_tool_calling_loop.py)，专门观察三件事：**模型何时自主触发工具、并行多工具的消息配对回填、以及后端硬熔断**。

---

## 1. 脚本设计与完整实现

脚本复用 [practice/config.py](../practice/config.py) 读取 `.env`，在内存中准备 5 本模拟书架数据，提供两个本地只读工具：

- `list_books(status=None)`：按阅读状态筛选书单（不传查全部，传非法状态返回 `{"error": ...}`）；
- `get_reading_stats()`：用 Python 精确计算总本数、各状态数量与已评分书的平均分。

完整源码见 [practice/05_tool_calling_loop.py](../practice/05_tool_calling_loop.py)：

```python
"""脱离业务库独立演练多轮 Tool Calling 循环、并行工具调用与最大轮数熔断。"""

import json

from config import API_KEY, BASE_URL, MODEL
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

FAKE_BOOKS = [
    {"title": "活着", "author": "余华", "status": "finished", "rating": 5},
    {"title": "三体", "author": "刘慈欣", "status": "reading", "rating": None},
    {"title": "百年孤独", "author": "加西亚·马尔克斯", "status": "want", "rating": None},
    {"title": "人类简史", "author": "尤瓦尔·赫拉利", "status": "finished", "rating": 4},
    {"title": "深度工作", "author": "卡尔·纽波特", "status": "reading", "rating": 3},
]


def list_books(status: str | None = None) -> dict:
    """按阅读状态筛选本地假书架；不传状态时返回全部，非法状态返回错误供模型自纠。"""
    print(f"开始调用 list_book 函数，参数是{status}")

    # 1. 必须先放行 status is None（模型查“全部书架”时不传该参数）；
    #    如果把枚举校验写在前面，None 会被误判成非法状态，导致查全部成为死代码
    if status is None:
        return {"count": len(FAKE_BOOKS), "items": FAKE_BOOKS}

    # 2. 非法枚举不抛 500，返回带合法取值提示的错误字典让模型下一轮自纠
    if status not in ("want", "reading", "finished"):
        return {"error": "status 只能是 want、reading、finished 之一"}

    filter_fake_books = list(filter(lambda b: b["status"] == status, FAKE_BOOKS))

    return {"count": len(filter_fake_books), "items": filter_fake_books}


def get_reading_stats() -> dict:
    """确定性统计假书架总本数、各状态数量与已评分书的平均分。"""
    print("开始调用 get_reading_stats 函数，没有参数")
    rating_total = 0
    rated_count = 0
    status_count = {}

    # 1. 单独统计已评分本数 rated_count（不能拿总本数 len(FAKE_BOOKS) 当分母，否则未评分的书会拉低均分）
    for book in FAKE_BOOKS:
        if book["rating"]:
            rating_total += book["rating"]
            rated_count += 1

        if status_count.get(book["status"]):
            status_count[book["status"]] += 1
        else:
            status_count[book["status"]] = 1

    # 2. 无评分时返回 None，避免除以 0 触发 ZeroDivisionError
    return {
        "avg_rating": round(rating_total / rated_count, 2) if rated_count > 0 else None,
        "total": len(FAKE_BOOKS),
        "status_count": status_count,
    }


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_books",
            "description": "根据阅读状态筛选书本",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["want", "reading", "finished"],
                        "description": "可选，按阅读状态筛选",
                    }
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_reading_stats",
            "description": "计算总本数、各状态本数、已评分书的平均分",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
]


TOOL_REGISTRY = {"list_books": list_books, "get_reading_stats": get_reading_stats}


def execute_tool(name: str, raw_arguments: str) -> str:
    """按白名单校验工具名与 JSON 参数并执行本地函数，异常转为错误 JSON 回传模型。"""
    # 1. 白名单拦住模型编造的未知工具名，绝不用 eval / getattr 动态执行
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"未知工具: {name}"}, ensure_ascii=False)

    # 2. 解析参数 JSON：部分上游对无参工具会传空串 "" 而不是 "{}"，直接 json.loads("") 会炸，需先兜底成 {}
    try:
        json_raw_arguments = json.loads(raw_arguments) if raw_arguments.strip() else {}
        if not isinstance(json_raw_arguments, dict):
            return json.dumps({"error": "参数解析后不是 dict"}, ensure_ascii=False)
        try:
            # 3. 用 ** 解包传参；如果模型塞了未声明的多余字段会抛 TypeError，捕获转错误 JSON 回传给模型自纠
            result = TOOL_REGISTRY[name](**json_raw_arguments)
            return json.dumps(result, ensure_ascii=False)
        except TypeError as exc:
            return json.dumps(
                {"error": f"函数调用失败，{type(exc).__name__}: {exc}"},
                ensure_ascii=False,
            )
    except json.JSONDecodeError:
        return json.dumps({"error": "参数解析失败"}, ensure_ascii=False)


def run_tool_loop(client: OpenAI, question: str, max_rounds: int = 4) -> None:
    """运行带最大轮数硬熔断的多轮 Tool Calling 循环，观察每轮 token 与协议消息流转。"""
    # 1. 初始化系统规则与用户提问
    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": "你是个人阅读助手，需要查书架或笔记数据时请调用工具。",
        },
        {"role": "user", "content": question},
    ]

    # 2. 按最大轮数上限循环调用模型（绝不写 while True 防死循环烧 token）：
    #    无 tool_calls 则收尾，有则执行工具并配对回填
    for round_num in range(1, max_rounds + 1):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2,
            max_tokens=500,
        )
        print(f"=====第{round_num}轮=====")
        print(f"结束原因：{resp.choices[0].finish_reason}")
        if resp.usage is not None:
            print(
                f"输入 tokens 消耗：{resp.usage.prompt_tokens}, "
                f"输出 tokens 消耗：{resp.usage.completion_tokens}"
            )

        print(f"工具调用的数量：{len(resp.choices[0].message.tool_calls or [])}")

        msg = resp.choices[0].message

        if not msg.tool_calls:
            print(f"最终回答：{msg.content}")
            messages.append({"role": "assistant", "content": msg.content})
            print(f"最终的 messages 结构：{messages}")
            return
        else:
            # 必须先回填完整 assistant 申请单，再紧跟每条 tool 结果（漏掉申请单或 tool_call_id 不配对都会报 400）；
            # model_dump(exclude_none=True) 既剔除 SDK 多余 None 字段，又保留 tool_calls 与推理扩展字段
            messages.append(msg.model_dump(exclude_none=True))
            # 模型可能一轮并行申请多个工具，必须遍历全部 tool_calls 逐条回填
            for tc in msg.tool_calls:
                print(f"要调用的函数：{tc.function.name}")
                print(f"函数所需要的参数：{tc.function.arguments}")
                content = execute_tool(tc.function.name, tc.function.arguments)
                print(f"调用工具后的 content：{content}")
                messages.append(
                    {"role": "tool", "tool_call_id": tc.id, "content": content}
                )

    # 3. 跑满轮数仍未产出最终回答时由后端强制熔断
    print("达到最大轮数上限，已熔断停止")
```

---

## 2. 运行观察：协议流转与 token 增长

运行 `uv run python practice/05_tool_calling_loop.py`，可以直观看到三个关键协议现象：

### 常识问答不触发工具，但 `tools` 定义仍占输入 token

问“一句话解释什么是 HTTP 状态码 404”，模型 1 轮直接 `finish_reason="stop"`，工具调用数为 `0`，但输入消耗已达 `368 tokens`——因为整份 `TOOLS` JSON Schema 每次都会被编码进上下文。

### 并行工具调用与梯形 token 增长

问“正在读哪些书？再统计全部书架各状态数量和平均分”时，第 1 轮返回 `finish_reason="tool_calls"` 且**单轮并行申请了 2 个工具**（`list_books` 与 `get_reading_stats`），输入为 `379 tokens`。

本地执行完并追回 1 条 `assistant` 申请单 + 2 条 `tool` JSON 后，第 2 轮输入涨到 `563 tokens`（+184 tokens），模型汇总真实数据后以 `stop` 收尾。

### 硬熔断立刻生效

同样的问题把 `max_rounds=1` 传入，执行完第 1 轮工具后循环结束，直接打印熔断提示退出，不会进入无限循环。

---

## 3. 本步亲手踩到的 3 个真坑

### 坑 1：`status=None` 判断写在白名单校验后面，查全部书架成了死代码

当模型想查“全部书架”时，不会传 `status` 参数（函数收到默认值 `None`）。初版把枚举校验写在了 `None` 判断前面，导致“不传状态”反而命中非法分支：

```python
# ❌ 初版：status 为 None 时先命中 not in，后面的 if status is None 永远执行不到
if status not in ("want", "reading", "finished"):
    return {"error": "状态不对"}

if status is None:
    return {"count": len(FAKE_BOOKS), "items": FAKE_BOOKS}

# ✅ 修复：先放行 None，再校验合法枚举，报错文案写明合法取值方便模型自纠
if status is None:
    return {"count": len(FAKE_BOOKS), "items": FAKE_BOOKS}

if status not in ("want", "reading", "finished"):
    return {"error": "status 只能是 want、reading、finished 之一"}
```

### 坑 2：平均分分母用错，模型一本正经复读错误数字

`FAKE_BOOKS` 一共 5 本书，只有 3 本有评分（5、4、3，总分 12），另外 2 本的 `rating` 是 `None`，已评分书的正确平均分应为 `4.0`。

初版拿总本数 `len(FAKE_BOOKS)` 当分母，算出了 `12 / 5 = 2.4`；模型拿到工具返回的 `2.4` 后，在最终回答里毫不犹豫地写出了“已评分书的平均分：2.4 分”。

```python
# ❌ 初版：把未评分的书也算进了分母，而且空书架时会触发 ZeroDivisionError
"avg_rating": round(rating_total / len(FAKE_BOOKS), 2)

# ✅ 修复：单独统计已评分本数 rated_count，无评分时返回 None
"avg_rating": round(rating_total / rated_count, 2) if rated_count > 0 else None
```

> **深刻教训**：把确定性计算交给后端代码，前提是后端代码自己不能算错——大模型不会替你核查工具返回的算术逻辑，只会把错误数字包装成非常流利的回答复读给用户。

### 坑 3：无参工具传空字符串 `""` 与 `assistant` 消息回传方式

部分 OpenAI 兼容上游在调用无参工具（如 `get_reading_stats`）时，`tc.function.arguments` 返回的是空串 `""` 而不是 `"{}"`。直接写 `json.loads(raw_arguments)` 会触发 `JSONDecodeError`，必须先兜底成 `{}`：

```python
# ✅ 兼容空串与空白字符串
json_raw_arguments = json.loads(raw_arguments) if raw_arguments.strip() else {}
```

另外，追回 `assistant` 消息时统一用 `msg.model_dump(exclude_none=True)`，既避免手拼字典漏掉 `tool_calls` 或推理模型的 `reasoning_content`，也避免直接塞 SDK 原始对象夹带 `refusal: None` 等冗余空字段。

---

## 4. 30 秒速查 Q&A

### Q1：问一个不需要查工具的常识题，传了 `tools` 参数会多花钱吗？

会的。整份 `TOOLS` JSON Schema 和字段描述在每次请求时都会编码进输入上下文并计入 `prompt_tokens`，哪怕模型最终决定不调用工具也已经扣费，所以工具数量和描述必须克制精炼。

### Q2：为什么解析无参工具的参数不能直接写 `json.loads(raw_arguments)`？

部分兼容上游在无参工具场景下会返回空串 `""` 而不是 `"{}"`，直接反序列化会报 `JSONDecodeError`，必须写成 `json.loads(raw_arguments) if raw_arguments.strip() else {}`。

### Q3：工具函数内部算错了数（比如平均分分母用错），模型会帮我们纠正吗？

不会。模型会直接信任工具返回的数字，并用极其流畅的语气把错误结果复读给用户，所以后端确定性统计逻辑本身必须经过严格校验。
