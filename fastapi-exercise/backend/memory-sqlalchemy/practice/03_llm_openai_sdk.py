"""用官方 openai SDK 重写非流式与流式多轮对话，对照裸 httpx 的封装边界。"""

import time

from config import API_KEY, BASE_URL, MODEL
from openai import APIError, APIStatusError, OpenAI
from openai.types import CompletionUsage
from openai.types.chat import ChatCompletionMessageParam


def chat_once(client: OpenAI, prompt: str) -> None:
    """发起一次非流式调用，观察 SDK 返回的强类型 Pydantic 对象。"""
    # 1. 组装带严格类型的消息列表并发起非流式请求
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

    # 2. 直接通过属性读取模型名、正文、结束原因和 token 消耗
    print(f"实际服务模型：{resp.model}")
    print(f"回复正文：{resp.choices[0].message.content}")
    print(f"结束原因：{resp.choices[0].finish_reason}")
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
    # 1. 初始化收集状态与单调计时起点
    reply_parts: list[str] = []
    finish_reason: str | None = None
    usage: CompletionUsage | None = None
    ttft: float | None = None
    start = time.perf_counter()

    # 2. 用 with 托管流式上下文，提前中断也能确保底层连接关闭
    with client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=200,
        stream=True,
        stream_options={"include_usage": True},
    ) as stream:
        for chunk in stream:
            # 先收 usage，再判空 choices，避免流尾统计帧被跳过
            if chunk.usage:
                usage = chunk.usage

            choices = chunk.choices or []
            if not choices:
                continue

            choice = choices[0]
            if choice.finish_reason is not None:
                finish_reason = choice.finish_reason

            piece = choice.delta.content if choice.delta else None
            if piece:
                reply_parts.append(piece)
                # 第一次拿到正文片段时记下首字延迟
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
            try:
                reply, reason, usage, ttft, total_sec = stream_chat(client, messages)
            except APIError as exc:
                print(f"请求失败：{exc}")
                print(type(exc).__name__)
                # 只有拿到 HTTP 响应的 APIStatusError 才有 status_code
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
