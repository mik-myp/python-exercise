"""Stage 2 接口端到端测试：聊天会话、多轮 Tool Calling、SSE 流式、调用账本、结构化提取与每日配额。"""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, LlmCallLog
from app.routers import chat as chat_router
from app.routers import notes as notes_router
from app.services.llm import LlmReply, LlmStreamStats
from app.services.quota import DEFAULT_DAILY_LLM_CALL_LIMIT


def _parse_sse_events(body: str) -> list[dict]:
    """解析 SSE 响应正文中的 data 帧为 Python 字典列表。"""
    events = []
    for block in body.strip().split("\n\n"):
        if not block.strip():
            continue
        assert block.startswith("data: "), f"非法 SSE 帧：{block!r}"
        events.append(json.loads(block[len("data: ") :]))
    return events


@pytest.fixture
def patch_stream_session_local(db_connection, monkeypatch):
    """让流式接口内部的 SessionLocal 也绑定在测试外层事务的 SAVEPOINT 上，确保可见且可回滚。"""

    def make_test_session():
        return Session(
            bind=db_connection,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        )

    monkeypatch.setattr(chat_router, "SessionLocal", make_test_session)


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("POST", "/api/v2/chat/sessions", {}),
        ("GET", "/api/v2/chat/sessions", None),
        ("GET", "/api/v2/chat/sessions/00000000-0000-0000-0000-000000000000/messages", None),
        (
            "POST",
            "/api/v2/chat/sessions/00000000-0000-0000-0000-000000000000/messages",
            {"content": "你好"},
        ),
        (
            "POST",
            "/api/v2/chat/sessions/00000000-0000-0000-0000-000000000000/messages/stream",
            {"content": "你好"},
        ),
        ("GET", "/api/v2/llm-logs", None),
        ("POST", "/api/v2/notes/00000000-0000-0000-0000-000000000000/extract", None),
    ],
)
def test_stage2_endpoints_require_authentication(client, method, path, payload):
    """Stage 2 全部新增接口未携带 Bearer Token 时统一返回 401。"""
    response = client.request(method, path, json=payload)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_chat_sessions_crud_and_ownership_isolation(client, auth, account):
    """覆盖默认/自定义会话创建、按活跃时间倒序排列与跨用户 404 隔离。"""
    s1 = client.post("/api/v2/chat/sessions", headers=auth, json={})
    assert s1.status_code == 201
    assert s1.json()["title"] == "新对话"

    s2 = client.post("/api/v2/chat/sessions", headers=auth, json={"title": "  数据库探讨  "})
    assert s2.status_code == 201
    assert s2.json()["title"] == "数据库探讨"

    listed = client.get("/api/v2/chat/sessions", headers=auth)
    assert listed.status_code == 200
    assert {item["session_id"] for item in listed.json()["items"]} == {
        s1.json()["session_id"],
        s2.json()["session_id"],
    }

    # 另一用户看不到本人会话，也不能读/写本人会话消息
    _, other_auth = account()
    assert client.get("/api/v2/chat/sessions", headers=other_auth).json()["items"] == []
    sid = s1.json()["session_id"]
    assert client.get(f"/api/v2/chat/sessions/{sid}/messages", headers=other_auth).status_code == 404
    assert (
        client.post(
            f"/api/v2/chat/sessions/{sid}/messages",
            headers=other_auth,
            json={"content": "越权提问"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v2/chat/sessions/{sid}/messages/stream",
            headers=other_auth,
            json={"content": "越权流式提问"},
        ).status_code
        == 404
    )


def test_sync_chat_multi_turn_budget_trim_and_failure_logging(client, auth, monkeypatch):
    """验证同步聊天多轮 seq 递增、历史裁剪生效、超长 422 拦截及上游失败记账不落脏消息。"""
    session_id = client.post("/api/v2/chat/sessions", headers=auth, json={"title": "同步对话"}).json()[
        "session_id"
    ]
    captured_messages: list[list[dict]] = []

    def fake_reply(messages, **kwargs):
        captured_messages.append(list(messages))
        return LlmReply(
            content=f"收到第 {len(captured_messages)} 轮",
            req_model="stub-req",
            res_model="stub-res",
            finish_reason="stop",
            prompt_tokens=20,
            completion_tokens=10,
            latency_ms=15,
        )

    monkeypatch.setattr(chat_router, "generate_chat_reply", fake_reply)

    # 1. 连续两轮对话，验证 seq 严格按 1, 2, 3, 4 递增且第 2 轮带入第 1 轮历史
    r1 = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth,
        json={"content": "第一句"},
    )
    assert r1.status_code == 201
    assert r1.json()["user_message"]["seq"] == 1
    assert r1.json()["assistant_message"]["seq"] == 2

    r2 = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth,
        json={"content": "第二句"},
    )
    assert r2.status_code == 201
    assert r2.json()["user_message"]["seq"] == 3
    assert r2.json()["assistant_message"]["seq"] == 4
    assert [m["content"] for m in captured_messages[1][1:]] == ["第一句", "收到第 1 轮", "第二句"]

    # 2. 单条超长消息直接门口 422，零上游调用、零新增账单
    logs_before = len(client.get("/api/v2/llm-logs", headers=auth).json()["items"])
    r_too_long = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth,
        json={"content": "字" * 2000},
    )
    assert r_too_long.status_code == 422
    assert len(captured_messages) == 2
    assert len(client.get("/api/v2/llm-logs", headers=auth).json()["items"]) == logs_before

    # 3. 上游报错返回 502：记 1 笔 error 账单，chat_messages 不增加脏记录
    def failing_reply(messages, **kwargs):
        raise RuntimeError("模拟上游失败")

    monkeypatch.setattr(chat_router, "generate_chat_reply", failing_reply)
    r_fail = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth,
        json={"content": "会失败的提问"},
    )
    assert r_fail.status_code == 502

    msgs = client.get(f"/api/v2/chat/sessions/{session_id}/messages", headers=auth).json()["items"]
    assert len(msgs) == 4
    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 3
    assert any(item["status"] == "error" and "模拟上游失败" in (item["error_message"] or "") for item in logs)


def test_sync_chat_tool_calling_loop_isolation_and_max_rounds(client, account, monkeypatch):
    """验证多轮 Tool Calling 查库联动、跨用户强隔离、坏参数自纠与 4 轮上限硬熔断。"""
    user_a, auth_a = account()
    user_b, auth_b = account()

    # 给用户 A 与用户 B 各自建书架与读书笔记，用于验证严格按服务端 user_id 隔离
    e_a = client.post(
        "/api/v2/entries",
        headers=auth_a,
        json={"title": "数据库系统内幕", "author": "Alex", "status": "finished", "rating": 5},
    ).json()
    client.post(
        "/api/v2/notes",
        headers=auth_a,
        json={"title": "WAL 笔记", "content": "预写日志保证崩溃恢复", "entry_id": e_a["entry_id"]},
    )
    client.post(
        "/api/v2/entries",
        headers=auth_b,
        json={"title": "B的绝密书目", "author": "Secret", "status": "reading", "rating": 1},
    )
    client.post(
        "/api/v2/notes",
        headers=auth_b,
        json={"title": "B的机密笔记", "content": "WAL 绝密内容"},
    )

    session_id = client.post("/api/v2/chat/sessions", headers=auth_a, json={"title": "工具测试"}).json()[
        "session_id"
    ]

    # 1. 第 1 轮触发并行工具（含越权塞 user_id 和合法查询），第 2 轮基于工具返回给出最终正文
    seen_tool_results: list[dict] = []
    round_idx = 0

    def fake_tool_loop(messages, **kwargs):
        nonlocal round_idx
        round_idx += 1
        if round_idx == 1:
            return LlmReply(
                content="",
                req_model="stub",
                res_model="stub",
                finish_reason="tool_calls",
                prompt_tokens=30,
                completion_tokens=15,
                latency_ms=10,
                tool_calls=[
                    {"id": "tc_1", "name": "get_my_reading_stats", "arguments": "{}"},
                    {"id": "tc_2", "name": "search_my_notes", "arguments": '{"q": "WAL"}'},
                    {
                        "id": "tc_3",
                        "name": "list_my_books",
                        "arguments": json.dumps({"user_id": user_b["id"]}),
                    },
                    {"id": "tc_4", "name": "unknown_tool", "arguments": "{}"},
                ],
                assistant_message={
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {"id": "tc_1", "type": "function", "function": {"name": "get_my_reading_stats", "arguments": "{}"}},
                        {"id": "tc_2", "type": "function", "function": {"name": "search_my_notes", "arguments": '{"q": "WAL"}'}},
                        {"id": "tc_3", "type": "function", "function": {"name": "list_my_books", "arguments": json.dumps({"user_id": user_b["id"]})}},
                        {"id": "tc_4", "type": "function", "function": {"name": "unknown_tool", "arguments": "{}"}},
                    ],
                },
            )

        # 第 2 轮校验回填的 tool 消息内容
        for msg in messages:
            if msg["role"] == "tool":
                seen_tool_results.append(json.loads(msg["content"]))
        return LlmReply(
            content="你有 1 本 5 分书和 1 篇 WAL 笔记。",
            req_model="stub",
            res_model="stub",
            finish_reason="stop",
            prompt_tokens=60,
            completion_tokens=20,
            latency_ms=12,
        )

    monkeypatch.setattr(chat_router, "generate_chat_reply", fake_tool_loop)
    res = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth_a,
        json={"content": "统计我的阅读情况并找 WAL 笔记"},
    )
    assert res.status_code == 201
    assert res.json()["assistant_message"]["content"] == "你有 1 本 5 分书和 1 篇 WAL 笔记。"

    # 校验工具返回：统计精准、搜索只命中 A 且零泄露 B、越权塞 user_id 被 TypeError 拦截转 JSON、未知工具被白名单拦截
    assert seen_tool_results[0]["total"] == 1
    assert seen_tool_results[0]["avg_rating"] == 5.0
    assert seen_tool_results[1]["count"] == 1
    assert seen_tool_results[1]["items"][0]["title"] == "WAL 笔记"
    assert "error" in seen_tool_results[2]
    assert "未知工具" in seen_tool_results[3]["error"]

    # 中间工具消息不污染 chat_messages，但 2 轮调用独立记入 2 笔 llm_call_logs
    history = client.get(f"/api/v2/chat/sessions/{session_id}/messages", headers=auth_a).json()["items"]
    assert len(history) == 2
    logs = client.get("/api/v2/llm-logs", headers=auth_a).json()["items"]
    assert len(logs) == 2

    # 2. 连续 4 轮一直调工具 -> 触发 MAX_TOOL_ROUNDS = 4 硬熔断返回 502，记 4 笔账、不落脏消息
    def infinite_tool(messages, **kwargs):
        return LlmReply(
            content="",
            req_model="stub",
            res_model="stub",
            finish_reason="tool_calls",
            prompt_tokens=10,
            completion_tokens=5,
            latency_ms=5,
            tool_calls=[{"id": "loop_tc", "name": "get_my_reading_stats", "arguments": "{}"}],
            assistant_message={
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {"id": "loop_tc", "type": "function", "function": {"name": "get_my_reading_stats", "arguments": "{}"}}
                ],
            },
        )

    monkeypatch.setattr(chat_router, "generate_chat_reply", infinite_tool)
    r_loop = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages",
        headers=auth_a,
        json={"content": "触发熔断"},
    )
    assert r_loop.status_code == 502
    assert "最大轮数" in r_loop.json()["detail"]
    assert len(client.get(f"/api/v2/chat/sessions/{session_id}/messages", headers=auth_a).json()["items"]) == 2
    assert len(client.get("/api/v2/llm-logs", headers=auth_a).json()["items"]) == 2 + chat_router.MAX_TOOL_ROUNDS


def test_stream_chat_success_errors_and_deleted_session_log(
    client, auth, db_connection, patch_stream_session_local, monkeypatch
):
    """验证流式 SSE 正常落库、超长 422、异常/空正文留账及推流中途删会话仍留账单。"""
    session_id = client.post("/api/v2/chat/sessions", headers=auth, json={"title": "流式测试"}).json()[
        "session_id"
    ]

    # 1. 推流前超长输入直接返 422 JSON
    r_long = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages/stream",
        headers=auth,
        json={"content": "字" * 2500},
    )
    assert r_long.status_code == 422

    # 2. 正常推流：delta + done 帧、禁用缓冲响应头、落库与记账完整
    async def fake_stream_ok(messages, stats: LlmStreamStats):
        stats.res_model = "stream-res"
        stats.finish_reason = "stop"
        stats.prompt_tokens = 11
        stats.completion_tokens = 7
        yield "流式"
        yield "回复"

    monkeypatch.setattr(chat_router, "stream_chat_reply", fake_stream_ok)
    r_ok = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages/stream",
        headers=auth,
        json={"content": "你好流式"},
    )
    assert r_ok.status_code == 200
    assert r_ok.headers["cache-control"] == "no-cache"
    assert r_ok.headers["x-accel-buffering"] == "no"
    events = _parse_sse_events(r_ok.text)
    assert events[:2] == [
        {"type": "delta", "content": "流式"},
        {"type": "delta", "content": "回复"},
    ]
    assert events[2]["type"] == "done"

    msgs = client.get(f"/api/v2/chat/sessions/{session_id}/messages", headers=auth).json()["items"]
    assert [m["content"] for m in msgs] == ["你好流式", "流式回复"]

    # 3. 推流中报错：记 error 账单，发 error 帧，消息表零新增
    async def fake_stream_err(messages, stats: LlmStreamStats):
        stats.res_model = "stream-res"
        yield "半截"
        raise RuntimeError("流中途中断")

    monkeypatch.setattr(chat_router, "stream_chat_reply", fake_stream_err)
    r_err = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages/stream",
        headers=auth,
        json={"content": "中途失败"},
    )
    assert r_err.status_code == 200
    err_events = _parse_sse_events(r_err.text)
    assert err_events[-1]["type"] == "error"
    assert len(client.get(f"/api/v2/chat/sessions/{session_id}/messages", headers=auth).json()["items"]) == 2

    # 4. 推流空正文：记 error 账单并推 error 帧
    async def fake_stream_empty(messages, stats: LlmStreamStats):
        stats.res_model = "stream-res"
        if False:
            yield ""

    monkeypatch.setattr(chat_router, "stream_chat_reply", fake_stream_empty)
    r_empty = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages/stream",
        headers=auth,
        json={"content": "空流"},
    )
    assert _parse_sse_events(r_empty.text) == [{"type": "error", "detail": "模型返回正文为空"}]

    # 5. 推流中途会话被删：消息不落库，但仍以 session_id=None 保留 error 账单
    async def fake_stream_delete_midway(messages, stats: LlmStreamStats):
        with Session(
            bind=db_connection,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        ) as delete_db:
            target = delete_db.get(ChatSession, session_id)
            assert target is not None
            delete_db.delete(target)
            delete_db.commit()
        yield "删会话后吐字"

    monkeypatch.setattr(chat_router, "stream_chat_reply", fake_stream_delete_midway)
    r_del = client.post(
        f"/api/v2/chat/sessions/{session_id}/messages/stream",
        headers=auth,
        json={"content": "删会话测试"},
    )
    assert _parse_sse_events(r_del.text)[-1] == {"type": "error", "detail": "会话不存在"}

    # 核对删会话后：前面 3 笔账单通过 ON DELETE SET NULL 保留，加上第 4 笔 session_id=None 共 4 笔
    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 4
    assert all(item["session_id"] is None for item in logs)
    assert all(item["assistant_message_id"] is None for item in logs)


def test_note_extract_success_retry_exhaustion_and_isolation(client, auth, account, monkeypatch):
    """验证读书笔记结构化提取：一次成功、脏 JSON 错误回传二次成功、3 次失败 502 与跨用户 404 零记账。"""
    note_id = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "事务笔记", "content": "ACID 保证原子性与一致性，非常推荐精读。"},
    ).json()["note_id"]

    valid_json = json.dumps(
        {
            "summary": "总结了事务的 ACID 特性。",
            "key_points": ["原子性", "一致性"],
            "sentiment": "positive",
            "suggested_tags": ["数据库", "事务"],
        },
        ensure_ascii=False,
    )

    # 1. 跨用户越权返回 404 且零账单
    _, other_auth = account()
    assert client.post(f"/api/v2/notes/{note_id}/extract", headers=other_auth).status_code == 404
    assert client.get("/api/v2/llm-logs", headers=other_auth).json()["items"] == []

    # 2. 一次提取成功 -> attempts=1，记 1 笔 ok 账单
    monkeypatch.setattr(
        notes_router,
        "generate_chat_reply",
        lambda messages, **kw: LlmReply(content=valid_json, req_model="m", res_model="m", latency_ms=10),
    )
    r_ok = client.post(f"/api/v2/notes/{note_id}/extract", headers=auth)
    assert r_ok.status_code == 200
    assert r_ok.json()["attempts"] == 1
    assert r_ok.json()["extract"]["sentiment"] == "positive"

    # 3. 首次脏 JSON -> 回传校验报错 -> 第 2 次修正成功（attempts=2，账本新增 1 error + 1 ok）
    extract_calls = []

    def retry_then_ok(messages, **kw):
        extract_calls.append(list(messages))
        if len(extract_calls) == 1:
            return LlmReply(content='{"summary": "缺字段"}', req_model="m", res_model="m", latency_ms=8)
        assert "未通过结构化校验" in messages[-1]["content"]
        return LlmReply(content=valid_json, req_model="m", res_model="m", latency_ms=9)

    monkeypatch.setattr(notes_router, "generate_chat_reply", retry_then_ok)
    r_retry = client.post(f"/api/v2/notes/{note_id}/extract", headers=auth)
    assert r_retry.status_code == 200
    assert r_retry.json()["attempts"] == 2

    # 4. 连续 3 次脏 JSON -> 停止重试返回 502，共记 3 笔 error 账单
    monkeypatch.setattr(
        notes_router,
        "generate_chat_reply",
        lambda messages, **kw: LlmReply(content="not json", req_model="m", res_model="m", latency_ms=5),
    )
    r_exhausted = client.post(f"/api/v2/notes/{note_id}/extract", headers=auth)
    assert r_exhausted.status_code == 502

    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 1 + 2 + 3
    assert sum(1 for item in logs if item["status"] == "ok") == 2
    assert sum(1 for item in logs if item["status"] == "error") == 4


def test_daily_llm_quota_enforced_across_all_three_endpoints(
    client, account, db_connection, monkeypatch
):
    """验证每日配额守卫：不计昨天、达上限拦同步/流式/提取为 429、不损 404 顺序且跨用户独立。"""
    user_a, auth_a = account()
    _, auth_b = account()

    sess_a = client.post("/api/v2/chat/sessions", headers=auth_a, json={}).json()["session_id"]
    note_a = client.post("/api/v2/notes", headers=auth_a, json={"title": "配额笔记", "content": "正文"}).json()[
        "note_id"
    ]
    sess_b = client.post("/api/v2/chat/sessions", headers=auth_b, json={}).json()["session_id"]

    # 写入昨天 5 条（不计入）+ 今日刚好达到 DEFAULT_DAILY_LLM_CALL_LIMIT 条（触发拦截）
    yesterday = datetime.now(UTC) - timedelta(days=1)
    now = datetime.now(UTC)
    with Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as db:
        db.add_all(
            [
                LlmCallLog(user_id=user_a["id"], req_model="m", status="ok", latency_ms=1, created_at=yesterday)
                for _ in range(5)
            ]
        )
        db.add_all(
            [
                LlmCallLog(user_id=user_a["id"], req_model="m", status="ok", latency_ms=1, created_at=now)
                for _ in range(DEFAULT_DAILY_LLM_CALL_LIMIT)
            ]
        )
        db.commit()

    called = False

    def should_not_call(*args, **kwargs):
        nonlocal called
        called = True
        return LlmReply(content="ok", req_model="m", res_model="m", latency_ms=1)

    monkeypatch.setattr(chat_router, "generate_chat_reply", should_not_call)
    monkeypatch.setattr(notes_router, "generate_chat_reply", should_not_call)

    # 1. 用户 A 的三条调模型路径全部被 429 拦截，且零上游调用
    assert (
        client.post(f"/api/v2/chat/sessions/{sess_a}/messages", headers=auth_a, json={"content": "hi"}).status_code
        == 429
    )
    assert (
        client.post(
            f"/api/v2/chat/sessions/{sess_a}/messages/stream", headers=auth_a, json={"content": "hi"}
        ).status_code
        == 429
    )
    assert client.post(f"/api/v2/notes/{note_a}/extract", headers=auth_a).status_code == 429
    assert called is False

    # 2. 用户 A 访问不存在的资源仍先返回 404，不提前暴露配额状态
    assert (
        client.post(
            "/api/v2/chat/sessions/00000000-0000-0000-0000-000000000000/messages",
            headers=auth_a,
            json={"content": "hi"},
        ).status_code
        == 404
    )

    # 3. 用户 B 配额独立，正常放行调用
    res_b = client.post(f"/api/v2/chat/sessions/{sess_b}/messages", headers=auth_b, json={"content": "B正常提问"})
    assert res_b.status_code == 201
    assert called is True
