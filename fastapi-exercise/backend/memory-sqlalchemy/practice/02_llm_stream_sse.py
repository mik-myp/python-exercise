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

    # 2. 初始化本轮收集状态和计时起点（用 list 收集片段，最后一次性 join）
    reply_parts: list[str] = []
    finish_reason: str | None = None
    usage: dict | None = None
    ttft: float | None = None
    start = time.perf_counter()

    # 3. 建立流式连接，拿到响应头就立刻往下走，退出 with 自动关连接
    with client.stream("POST", f"{BASE_URL}/chat/completions", json=payload) as resp:
        # 流式模式默认没把响应体读进内存，报错前先 read() 才能读 resp.text
        if resp.is_error:
            resp.read()
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")

        # 4. 逐行读 SSE 文本：可能是空行、": keep-alive" 注释、"data: {...}" 或 "data: [DONE]"
        for line in resp.iter_lines():
            if not line or not line.startswith("data: "):
                continue

            raw_data = line.removeprefix("data: ").strip()
            # "[DONE]" 不是 JSON，必须先拦住再 loads
            if raw_data == "[DONE]":
                break

            # 正常会依次收到 4 种帧：
            #   首帧（没 content）：{"choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": null}], "usage": null}
            #   中间帧（增量正文）：{"choices": [{"index": 0, "delta": {"content": "好的"}, "finish_reason": null}], "usage": null}
            #   结束帧（停止原因）：{"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}], "usage": null}
            #   统计帧（空 choices）：{"choices": [], "usage": {"prompt_tokens": 33, "completion_tokens": 33, "total_tokens": 66}}
            chunk = json.loads(raw_data)

            # 先收 usage，避免最后的统计帧因为 choices 为空被下面 continue 跳过
            if chunk.get("usage"):
                usage = chunk["usage"]

            choices = chunk.get("choices") or []
            if not choices:
                continue

            choice = choices[0]
            if choice.get("finish_reason") is not None:
                finish_reason = choice["finish_reason"]

            # 首帧和结束帧没有 content，用 .get() 防 KeyError
            delta = choice.get("delta") or {}
            piece = delta.get("content")
            if piece:
                reply_parts.append(piece)
                # 第一次拿到正文片段时记下首字延迟
                if ttft is None:
                    ttft = time.perf_counter() - start
                # 不换行 + 立刻刷缓冲区，终端才能逐字蹦出来
                print(piece, end="", flush=True)

    # 5. 流结束后补换行并算总耗时
    print()
    total_sec = time.perf_counter() - start
    return "".join(reply_parts), finish_reason, usage, ttft, total_sec


def main() -> None:
    """启动终端多轮聊天，验证上下文拼接、流式输出和耗时统计。"""
    # 1. 启动前检查必填环境变量
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    # 2. 准备鉴权头和多轮对话历史（从 system 提示词起步）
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
            # try 只包外部请求；失败就弹掉刚加进去的 user，避免下次出现两条连续 user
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
