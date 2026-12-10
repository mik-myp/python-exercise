"""封装面向业务层的同步与异步 LLM 调用，以及 SSE 帧格式化工具。"""

import json
import random
import time
import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    OpenAI,
)
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from app.config import API_KEY, BASE_URL, MODEL

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}  # 可重试状态码集合

LLM_MAX_RETRIES = 2  # 最多重试 2 次，即总共最多发 3 次请求

LLM_RETRY_BASE_DELAY = 0.5  # 基础重试延迟时间

LLM_RETRY_MAX_DELAY = 5.0  # 最大重试延迟时间，避免请求头中 Retry-After 值太大或者不合法

# 结构化提取最大尝试次数：1 次首次调用 + 最多 2 次错误回传重试，防止死循环烧预算
MAX_ATTEMPTS = 3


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
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    assistant_message: dict[str, Any] | None = None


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
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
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

    if tools is not None:
        config["tools"] = tools

    if tool_choice is not None:
        config["tool_choice"] = tool_choice

    # 2. 用 with 托管客户端连接池，记录本次上游调用耗时（毫秒）
    with OpenAI(
        base_url=BASE_URL,
        api_key=API_KEY,
        timeout=60.0,
        max_retries=0,
    ) as client:
        start = time.perf_counter()
        # 开始循环判断是否需要重试
        for attempt in range(LLM_MAX_RETRIES + 1):
            try:
                resp: ChatCompletion = client.chat.completions.create(**config)
                # 成功拿到上游的请求，直接退出循环，正常返回
                break
            except Exception as exc:
                # 遇到报错，判断是否可以重试
                retry_able = is_retryable_llm_error(exc)
                if retry_able and attempt < LLM_MAX_RETRIES:
                    # 计算延迟时间
                    retry_delay = compute_retry_delay(attempt, exc)
                    time.sleep(retry_delay)
                else:
                    # 原样重抛原始异常（保留 401/503 类型、状态码与错误详情）
                    raise

        latency_ms = int((time.perf_counter() - start) * 1000)

        # 3. 判空 choices 与返回体：仅在既无正文又无 tool_calls 时视为空回复报错
        if not resp.choices:
            raise RuntimeError("模型返回正文为空")

        msg = resp.choices[0].message

        content = msg.content or ""

        raw_tool_calls = msg.tool_calls or []

        if content == "" and not raw_tool_calls:
            raise RuntimeError("模型返回正文为空")

        # 4. 提取纯字典结构解耦 SDK 类，并保留 exclude_none 后的完整 assistant 消息供多轮回传
        return LlmReply(
            content=content,
            req_model=MODEL,
            res_model=resp.model,
            finish_reason=resp.choices[0].finish_reason,
            prompt_tokens=resp.usage.prompt_tokens if resp.usage else None,
            completion_tokens=resp.usage.completion_tokens if resp.usage else None,
            latency_ms=latency_ms,
            tool_calls=[
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                }
                for tc in raw_tool_calls
            ],
            assistant_message=msg.model_dump(exclude_none=True),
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
    async with AsyncOpenAI(  # noqa: SIM117
        base_url=BASE_URL,
        api_key=API_KEY,
        timeout=60.0,
        max_retries=0,
    ) as client:
        # 开始循环判断是否需要重试
        for attempt in range(LLM_MAX_RETRIES + 1):
            # 是否已经吐字：没吐字可以安全重试，吐字了就绝对不能重试
            yielded_any = False
            try:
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
                            yielded_any = True
                            yield piece
                    # 直接结束这个异步生成器（不然会多跑下一轮循环！）
                    return
            except Exception as exc:
                # 遇到报错，判断是否可以重试
                retry_able = is_retryable_llm_error(exc)
                if retry_able and attempt < LLM_MAX_RETRIES and not yielded_any:
                    # 计算延迟时间
                    retry_delay = compute_retry_delay(attempt, exc)
                    await asyncio.sleep(retry_delay)
                else:
                    # 原样重抛原始异常（保留 401/503 类型、状态码与错误详情）
                    raise


def is_retryable_llm_error(exc: Exception) -> bool:
    """判断本次上游异常是否属于可重试的瞬时故障（超时、断连、429、5xx）。"""
    # 上游超时 ｜ 网络连接错误 -> 可以重试
    if isinstance(exc, (APITimeoutError, APIConnectionError)):
        return True
    # 根据状态码判断是否可以重试：408, 429, 500, 502, 503, 504
    if isinstance(exc, APIStatusError):
        return exc.status_code in RETRYABLE_STATUS_CODES

    return False


def compute_retry_delay(
    attempt: int,
    exc: Exception,
    base_delay: float = LLM_RETRY_BASE_DELAY,
    max_delay: float = LLM_RETRY_MAX_DELAY,
) -> float:
    """计算第 attempt 次失败（从 0 计）后的退避秒数：优先尊重 Retry-After，否则指数退避加抖动并封顶。"""
    # 如果是 429 的情况，则优先按照请求头中的 retry-after 值来计算，但不能超过最大的延迟时间
    if isinstance(exc, APIStatusError):
        retry_after = exc.response.headers.get("retry-after")
        try:
            # 请求头中可能会没有 retry-after
            if retry_after is not None:
                seconds = float(retry_after)
                # 请求头中的 retry-after 小于等于 0，退回默认方式：指数级退避
                if seconds <= 0:
                    raise ValueError
                return min(seconds, max_delay)
        except ValueError:
            # 请求头中的 retry-after 不合法，退回默认方式：指数级退避
            pass
    # 随机抖动 0 ～ 0.25
    random_delay = random.uniform(0, base_delay * 0.5)

    # 指数级退避
    exponent_delay = base_delay * (2**attempt)

    # 最后得到的延迟时间：指数级退避 + 随机抖动
    final_delay = exponent_delay + random_delay

    return min(final_delay, max_delay)
