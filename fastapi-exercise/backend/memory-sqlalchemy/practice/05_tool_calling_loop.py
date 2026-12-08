"""脱离业务库独立演练多轮 Tool Calling 循环、并行工具调用与最大轮数熔断。"""

import json

from config import API_KEY, BASE_URL, MODEL
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

FAKE_BOOKS = [
    {
        "title": "活着",
        "author": "余华",
        "status": "finished",
        "rating": 5,
    },
    {
        "title": "三体",
        "author": "刘慈欣",
        "status": "reading",
        "rating": None,
    },
    {
        "title": "百年孤独",
        "author": "加西亚·马尔克斯",
        "status": "want",
        "rating": None,
    },
    {
        "title": "人类简史",
        "author": "尤瓦尔·赫拉利",
        "status": "finished",
        "rating": 4,
    },
    {
        "title": "深度工作",
        "author": "卡尔·纽波特",
        "status": "reading",
        "rating": 3,
    },
]


def list_books(status: str | None = None) -> dict:
    """按阅读状态筛选本地假书架；不传状态时返回全部，非法状态返回错误供模型自纠。"""
    print(f"开始调用 list_book 函数，参数是{status}")

    if status is None:
        return {"count": len(FAKE_BOOKS), "items": FAKE_BOOKS}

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

    for book in FAKE_BOOKS:
        if book["rating"]:
            rating_total += book["rating"]
            rated_count += 1

        if status_count.get(book["status"]):
            status_count[book["status"]] += 1
        else:
            status_count[book["status"]] = 1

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
    # 1. 白名单拦住模型编造的未知工具名
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"未知工具: {name}"}, ensure_ascii=False)

    # 2. 解析参数 JSON（兼容无参工具传空串）并校验顶层为字典
    try:
        json_raw_arguments = json.loads(raw_arguments) if raw_arguments.strip() else {}
        if not isinstance(json_raw_arguments, dict):
            return json.dumps({"error": "参数解析后不是 dict"}, ensure_ascii=False)
        try:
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

    # 2. 按最大轮数上限循环调用模型：无 tool_calls 则收尾，有则执行工具并配对回填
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
            # 保留完整 assistant 申请单（剔除 None 冗余字段，同时兼容推理扩展字段）
            messages.append(msg.model_dump(exclude_none=True))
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


def main():
    """依次演示不调工具直答、并行多工具联动与 max_rounds=1 硬熔断三个场景。"""
    with OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:
        run_tool_loop(client, "一句话解释什么是 HTTP 状态码 404")
        run_tool_loop(
            client,
            "我书架上正在读哪些书？另外帮我统计一下全部书架的各状态数量和平均分。",
        )
        run_tool_loop(
            client,
            "我书架上正在读哪些书？另外帮我统计一下全部书架的各状态数量和平均分。",
            1,
        )


if __name__ == "__main__":
    main()
