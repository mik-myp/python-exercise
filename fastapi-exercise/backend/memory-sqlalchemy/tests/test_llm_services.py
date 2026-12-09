"""Stage 2 纯逻辑服务测试：Context Budget 裁剪、故障分类与指数退避重试、Prompt 版本化。"""

import asyncio
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, APIStatusError, APITimeoutError

from app.prompts import build_note_extract_messages
from app.services import llm
from app.services.context import (
    ContextBudgetExceededError,
    build_chat_messages_with_budget,
    estimate_message_tokens,
    estimate_text_tokens,
)

FAKE_REQUEST = httpx.Request("POST", "https://example.com/v1/chat/completions")


def _status_error(code: int, headers: dict[str, str] | None = None) -> APIStatusError:
    """构造带指定状态码与响应头的 OpenAI APIStatusError 桩异常。"""
    response = httpx.Response(code, headers=headers or {}, request=FAKE_REQUEST)
    return APIStatusError("upstream error", response=response, body=None)


# --- 1. Context Budget 与历史裁剪 ---


def test_estimate_text_and_message_tokens():
    """验证空串、纯 ASCII、中英混合、长串无浮点漂移与消息模板包装开销。"""
    assert estimate_text_tokens("") == 0
    assert estimate_text_tokens("hello!") == 2
    assert estimate_text_tokens("你好ab") == 4
    # 33 个 ASCII 字符使用整数计数，避免 1/3 浮点累加误抬高到 12
    assert estimate_text_tokens("a" * 33) == 11
    assert estimate_message_tokens({"role": "user", "content": "你好"}) == 7
    assert estimate_message_tokens({"role": "user", "content": None}) == 4


def test_build_chat_messages_budget_trimming_and_orphan_guard():
    """验证正常全保留、倒序裁剪不跳序、孤儿 assistant 头部 pop(0) 清理与超限抛错。"""
    history = [
        {"role": "user", "content": "一问"},
        {"role": "assistant", "content": "一答"},
        {"role": "user", "content": "二问"},
        {"role": "assistant", "content": "二答"},
    ]

    # 1. 预算充足时保留全部历史
    msgs_all, dropped_all = build_chat_messages_with_budget(
        "你好", history, "继续", max_context_tokens=100, output_reserve_tokens=15
    )
    assert dropped_all == 0
    assert [m["content"] for m in msgs_all] == ["你好", "一问", "一答", "二问", "二答", "继续"]

    # 2. 预算 50（剩余历史预算 19）：倒序保留最近完整一轮
    msgs_50, dropped_50 = build_chat_messages_with_budget(
        "你好", history, "继续", max_context_tokens=50, output_reserve_tokens=15
    )
    assert dropped_50 == 2
    assert [(m["role"], m["content"]) for m in msgs_50] == [
        ("system", "你好"),
        ("user", "二问"),
        ("assistant", "二答"),
        ("user", "继续"),
    ]

    # 3. 预算 55（剩余历史预算 24）：刚好装下 3 条时弹掉头部孤儿 assistant("一答")
    msgs_55, dropped_55 = build_chat_messages_with_budget(
        "你好", history, "继续", max_context_tokens=55, output_reserve_tokens=15
    )
    assert dropped_55 == 2
    assert [(m["role"], m["content"]) for m in msgs_55] == [
        ("system", "你好"),
        ("user", "二问"),
        ("assistant", "二答"),
        ("user", "继续"),
    ]

    # 4. 固定开销超过总预算时直接抛出 ContextBudgetExceededError
    with pytest.raises(ContextBudgetExceededError):
        build_chat_messages_with_budget(
            "你好", history, "继续", max_context_tokens=20, output_reserve_tokens=15
        )


def test_build_chat_messages_extra_reserve_and_no_skip():
    """验证额外工具预留会压缩历史预算，且遇到超长消息立即 break 不跳过旧短消息。"""
    history = [
        {"role": "user", "content": "短问"},
        {"role": "assistant", "content": "短答"},
        {"role": "user", "content": "长" * 20},
        {"role": "assistant", "content": "最新答"},
    ]

    # 预算 60 - 固定(15+10+7+7+2=41) = 19；"最新答"(9) 装入后剩 10，
    # 遇到 "长"*20(34) 立即 break，绝不跳过它去装更早的 "短问"/"短答"；
    # 翻回正序后唯一的 "最新答" 是孤儿 assistant，也会被 pop(0) 弹掉
    msgs, dropped = build_chat_messages_with_budget(
        "你好",
        history,
        "继续",
        max_context_tokens=60,
        output_reserve_tokens=15,
        extra_reserve_tokens=10,
    )
    assert dropped == 4
    assert [m["content"] for m in msgs] == ["你好", "继续"]


# --- 2. 故障分类、退避计算与同步/流式重试 ---


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (APITimeoutError(request=FAKE_REQUEST), True),
        (APIConnectionError(request=FAKE_REQUEST), True),
        (_status_error(408), True),
        (_status_error(429), True),
        (_status_error(500), True),
        (_status_error(503), True),
        (_status_error(400), False),
        (_status_error(401), False),
        (_status_error(403), False),
        (_status_error(404), False),
        (RuntimeError("模型返回正文为空"), False),
    ],
)
def test_is_retryable_llm_error(exc, expected):
    """永久错误不重试，超时/断连/408/429/5xx 判定为可重试。"""
    assert llm.is_retryable_llm_error(exc) is expected


def test_compute_retry_delay_backoff_jitter_and_retry_after():
    """验证指数退避加抖动、Retry-After 优先与封顶，以及无头/非法头/<=0 回退。"""
    d0 = llm.compute_retry_delay(0, _status_error(503))
    d1 = llm.compute_retry_delay(1, _status_error(503))
    d_capped = llm.compute_retry_delay(10, _status_error(503))

    assert 0.5 <= d0 <= 0.75
    assert 1.0 <= d1 <= 1.25
    assert d_capped == llm.LLM_RETRY_MAX_DELAY

    # 带合法 Retry-After 优先采用，超大值封顶，无头/非法/0/负数回退指数退避
    assert llm.compute_retry_delay(0, _status_error(429, {"Retry-After": "3"})) == 3.0
    assert llm.compute_retry_delay(0, _status_error(429, {"Retry-After": "3600"})) == 5.0
    assert 0.5 <= llm.compute_retry_delay(0, _status_error(429)) <= 0.75
    assert 0.5 <= llm.compute_retry_delay(0, _status_error(429, {"Retry-After": "abc"})) <= 0.75
    assert 0.5 <= llm.compute_retry_delay(0, _status_error(429, {"Retry-After": "0"})) <= 0.75
    assert 0.5 <= llm.compute_retry_delay(0, _status_error(429, {"Retry-After": "-2"})) <= 0.75


def test_generate_chat_reply_retry_and_permanent_failure(monkeypatch):
    """验证同步调用显式关闭 SDK 黑盒重试，瞬时故障自愈、401 立刻重抛、额度耗尽抛出。"""

    class FakeMsg:
        content = "同步重试成功"
        tool_calls = None

        def model_dump(self, exclude_none=True):
            return {"role": "assistant", "content": self.content}

    fake_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=FakeMsg(), finish_reason="stop")],
        model="fake-res-model",
        usage=SimpleNamespace(prompt_tokens=12, completion_tokens=6),
    )

    def run_stub(outcomes):
        calls, sleeps = [], []

        class FakeClient:
            def __init__(self, **kw):
                assert kw.get("max_retries") == 0
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(create=self._create)
                )

            def _create(self, **kw):
                idx = len(calls)
                calls.append(idx)
                item = outcomes[idx]
                if isinstance(item, Exception):
                    raise item
                return item

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

        monkeypatch.setattr(llm, "OpenAI", FakeClient)
        monkeypatch.setattr(llm.time, "sleep", lambda s: sleeps.append(s))
        monkeypatch.setattr(llm, "BASE_URL", "http://stub")
        monkeypatch.setattr(llm, "API_KEY", "stub-key")
        monkeypatch.setattr(llm, "MODEL", "stub-model")
        return llm.generate_chat_reply([{"role": "user", "content": "hi"}]), calls, sleeps

    # 1. 429 -> 503 -> 200 自愈成功
    reply, calls, sleeps = run_stub([_status_error(429), _status_error(503), fake_resp])
    assert reply.content == "同步重试成功"
    assert len(calls) == 3
    assert len(sleeps) == 2

    # 2. 401 永久错误绝不重试，且原样重抛 APIStatusError
    with pytest.raises(APIStatusError) as err_401:
        run_stub([_status_error(401), fake_resp])
    assert err_401.value.status_code == 401

    # 3. 连续 3 次 503 耗尽重试额度后原样抛出最后一次 503
    with pytest.raises(APIStatusError) as err_503:
        run_stub([_status_error(503), _status_error(503), _status_error(503)])
    assert err_503.value.status_code == 503


def test_stream_chat_reply_retry_only_before_first_chunk(monkeypatch):
    """验证流式仅在未吐字前可异步退避重试，一旦吐出首帧中途断流绝不重连。"""

    def chunk(text: str | None, finish: str | None = None, usage=None):
        choices = (
            [SimpleNamespace(finish_reason=finish, delta=SimpleNamespace(content=text))]
            if text is not None or finish is not None
            else []
        )
        return SimpleNamespace(usage=usage, model="fake-stream-model", choices=choices)

    class FakeStream:
        def __init__(self, items):
            self._items = items

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def __aiter__(self):
            return self._gen()

        async def _gen(self):
            for item in self._items:
                if isinstance(item, Exception):
                    raise item
                yield item

    async def run_stream_stub(outcomes):
        calls, sleeps, pieces = [], [], []

        class FakeAsyncClient:
            def __init__(self, **kw):
                assert kw.get("max_retries") == 0
                self.chat = SimpleNamespace(
                    completions=SimpleNamespace(create=self._create)
                )

            async def _create(self, **kw):
                idx = len(calls)
                calls.append(idx)
                item = outcomes[idx]
                if isinstance(item, Exception):
                    raise item
                return FakeStream(item)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

        async def fake_sleep(seconds: float):
            sleeps.append(seconds)

        monkeypatch.setattr(llm, "AsyncOpenAI", FakeAsyncClient)
        monkeypatch.setattr(llm.asyncio, "sleep", fake_sleep)
        monkeypatch.setattr(llm, "BASE_URL", "http://stub")
        monkeypatch.setattr(llm, "API_KEY", "stub-key")
        monkeypatch.setattr(llm, "MODEL", "stub-model")

        stats = llm.LlmStreamStats()
        async for piece in llm.stream_chat_reply([{"role": "user", "content": "hi"}], stats):
            pieces.append(piece)
        return pieces, stats, calls, sleeps

    # 1. 建连阶段 503 自动重试并收集流尾 usage
    usage = SimpleNamespace(prompt_tokens=9, completion_tokens=4)
    pieces, stats, calls, sleeps = asyncio.run(
        run_stream_stub(
            [
                _status_error(503),
                [chunk("你"), chunk("好", finish="stop"), chunk(None, usage=usage)],
            ]
        )
    )
    assert pieces == ["你", "好"]
    assert stats.res_model == "fake-stream-model"
    assert stats.finish_reason == "stop"
    assert (stats.prompt_tokens, stats.completion_tokens) == (9, 4)
    assert len(calls) == 2
    assert len(sleeps) == 1

    # 2. 401 永久错误绝不重试
    with pytest.raises(APIStatusError) as err_401:
        asyncio.run(run_stream_stub([_status_error(401), [chunk("不应到达")]]))
    assert err_401.value.status_code == 401

    # 3. 已吐出 "你" 之后中途断流：绝不重连，立刻抛出 APIConnectionError
    with pytest.raises(APIConnectionError):
        asyncio.run(
            run_stream_stub(
                [[chunk("你"), APIConnectionError(request=FAKE_REQUEST)], [chunk("不应重连")]]
            )
        )


# --- 3. Prompt 版本化 ---


def test_build_note_extract_messages_versions_and_validation():
    """验证 v1/v2 定界标签差异以及非法版本号运行时拦截。"""
    v1_msgs = build_note_extract_messages("标题", "正文", "{}", version="v1")
    v2_msgs = build_note_extract_messages("标题", "正文", "{}", version="v2")

    assert "<note_content>" not in v1_msgs[1]["content"]
    assert "<note_content>" in v2_msgs[1]["content"]
    assert "</note_content>" in v2_msgs[1]["content"]

    with pytest.raises(ValueError, match="不支持的 Prompt 版本"):
        build_note_extract_messages("标题", "正文", "{}", version="v99")  # type: ignore[arg-type]
