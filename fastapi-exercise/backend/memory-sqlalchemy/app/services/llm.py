"""封装面向业务层的同步与异步 LLM 调用，以及 SSE 帧格式化工具。"""

import json
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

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


def generate_chat_reply(
    messages: list[ChatCompletionMessageParam],
    response_format: dict[str, Any] | None = None,
) -> LlmReply:
    """发一次同步非流式对话请求，校验非空后返回正文与调用统计。"""
    # 1. 延迟校验 LLM 配置，避免纯数据库迁移和旧业务测试在导入期被卡住
    if not BASE_URL or not API_KEY or not MODEL:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")

    config = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 1000,
    }

    if response_format is not None:
        config["response_format"] = response_format

    # 2. 用 with 托管客户端连接池，记录本次上游调用耗时（毫秒）
    with OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:
        start = time.perf_counter()
        resp = client.chat.completions.create(**config)
        latency_ms = int((time.perf_counter() - start) * 1000)

        # 3. 判空 choices 与正文，防止推理耗光或异常空回落库撞内容非空约束
        if not resp.choices:
            raise RuntimeError("模型返回正文为空")

        content = resp.choices[0].message.content or ""
        if content == "":
            raise RuntimeError("模型返回正文为空")

        # 4. 未返回 usage 时填 None 而不是 0，明确区分“未知”与“真消耗 0 token”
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

    # 2. 双层 async with 确保正常结束或客户端断连时立刻关闭上游连接；开启 include_usage 拿流尾账单
    async with AsyncOpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60.0) as client:  # noqa: SIM117
        async with await client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=1000,
            stream=True,
            stream_options={"include_usage": True},
        ) as stream:
            # 3. 先收 usage 和 model，再判空 choices，避免流尾空 choices 统计帧被 continue 跳过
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
