"""Stage 3（RAG v0）离线自动化测试：切块指纹、版本化入库、pgvector 强隔离检索与可信引用问答。"""

import json
import math

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, DocumentChunk, LlmCallLog
from app.prompts import RAG_NO_EVIDENCE_ANSWER, build_rag_ask_messages
from app.routers import rag as rag_router
from app.services import rag as rag_service
from app.services.llm import LlmReply
from app.services.quota import DEFAULT_DAILY_LLM_CALL_LIMIT
from app.services.rag import (
    EMBEDDING_DIM,
    compute_document_checksum,
    search_user_chunks,
    split_text,
)

TEST_EMBEDDING_MODEL = "test/fake-bge-m3"


def _make_unit_vector(x: float, y: float) -> list[float]:
    """构造 1024 维归一化测试向量（仅前两维非零，余弦相似度可精确心算）。"""
    norm = math.hypot(x, y)
    vec = [0.0] * EMBEDDING_DIM
    vec[0] = x / norm
    vec[1] = y / norm
    return vec


def _semantic_stub_vector(text: str) -> list[float]:
    """根据测试文本主题返回确定性方向向量：数据库=(1,0)，咖啡=(0.8,0.6)，食谱=(0,1)。"""
    if any(k in text for k in ("数据库", "PostgreSQL", "脏读", "事务")):
        return _make_unit_vector(1.0, 0.0)
    if any(k in text for k in ("咖啡", "水温", "手冲")):
        return _make_unit_vector(0.8, 0.6)
    return _make_unit_vector(0.0, 1.0)


@pytest.fixture
def db_session(db_connection):
    """绑定在单测外层事务 SAVEPOINT 上的会话，供直查或预置测试数据并在测完自动回滚。"""
    with Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as session:
        yield session


@pytest.fixture
def fake_embeddings(monkeypatch):
    """用本地确定性向量函数替换真实 Embedding 网关，记录每次调用以便断言零多余请求。"""
    calls: list[list[str]] = []

    def _fake_embed_texts(texts: list[str], *, model: str | None = None) -> list[list[float]]:
        calls.append(list(texts))
        return [_semantic_stub_vector(item) for item in texts]

    monkeypatch.setattr(rag_service, "EMBEDDING_MODEL", TEST_EMBEDDING_MODEL)
    monkeypatch.setattr(rag_service, "embed_texts", _fake_embed_texts)
    return calls


# =====================================================================
# 1. 纯函数与参数边界测试（零数据库、零联网）
# =====================================================================


def test_checksum_avoids_concat_collision_and_tracks_config():
    """内容指纹须防止标题与正文拼接碰撞，且模型或切块参数变化时自动失效。"""
    fp_a = compute_document_checksum("笔记\n\n第一段", "第二段", "bge-m3", 300, 60)
    fp_b = compute_document_checksum("笔记", "第一段\n\n第二段", "bge-m3", 300, 60)
    fp_model = compute_document_checksum("笔记\n\n第一段", "第二段", "other-model", 300, 60)
    fp_chunk = compute_document_checksum("笔记\n\n第一段", "第二段", "bge-m3", 500, 60)

    assert len(fp_a) == 64
    assert fp_a != fp_b
    assert fp_a != fp_model
    assert fp_a != fp_chunk


def test_split_text_sliding_window_and_guards():
    """固定窗口切块应正确重叠、不产生多余碎尾巴，并拦截非法参数与空白输入。"""
    assert split_text("abcdefghij", chunk_size=4, chunk_overlap=1) == [
        "abcd",
        "defg",
        "ghij",
    ]
    assert split_text("   \n\t  ") == []

    with pytest.raises(ValueError):
        split_text("hello", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=4, chunk_overlap=4)
    with pytest.raises(ValueError):
        split_text("hello", chunk_size=4, chunk_overlap=-1)


def test_build_rag_ask_messages_format_and_empty_guard():
    """RAG Prompt 构造须拦截空切片，并正确包裹多行上下文与问题标签。"""
    with pytest.raises(ValueError):
        build_rag_ask_messages("问题", [], "{}")

    msgs = build_rag_ask_messages(
        question="怎么防脏读",
        chunks=[
            {"chunk_id": "c1", "title": "PG", "content": "第一行\n第二行"},
            {"chunk_id": "c2", "title": "其他", "content": "内容二"},
        ],
        schema_json='{"type":"object"}',
    )
    assert len(msgs) == 2
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "user"
    user_content = msgs[1]["content"]
    assert isinstance(user_content, str)
    assert user_content.count("<context>") == 1
    assert user_content.count("</context>") == 1
    assert user_content.count("<question>") == 1
    assert "第一行\n第二行" in user_content
    assert "\n\n---\n\n" in user_content


def test_search_user_chunks_parameter_guards(db_session, fake_embeddings):
    """检索函数非法 top_k/min_score 抛 ValueError；纯空白提问零联网早退。"""
    with pytest.raises(ValueError):
        search_user_chunks(db_session, "u1", "hello", top_k=0)
    with pytest.raises(ValueError):
        search_user_chunks(db_session, "u1", "hello", min_score=1.5)
    with pytest.raises(ValueError):
        search_user_chunks(db_session, "u1", "hello", min_score=-1.1)

    assert search_user_chunks(db_session, "u1", "   ") == []
    assert fake_embeddings == []


# =====================================================================
# 2. 鉴权与请求校验边界
# =====================================================================


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("POST", "/api/v2/notes/00000000-0000-0000-0000-000000000000/index", None),
        ("POST", "/api/v2/rag/search", {"query": "hello"}),
        ("POST", "/api/v2/rag/ask", {"question": "hello"}),
    ],
)
def test_rag_endpoints_require_authentication(client, method, path, payload):
    """RAG 相关接口未携带 Bearer Token 时统一返回 401。"""
    resp = client.request(method, path, json=payload)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/v2/rag/search?foo=1", {"query": "hi"}),
        ("/api/v2/rag/search", {"query": "   "}),
        ("/api/v2/rag/search", {"query": "hi", "top_k": 21}),
        ("/api/v2/rag/search", {"query": "hi", "top_k": True}),
        ("/api/v2/rag/search", {"query": "hi", "min_score": 1.2}),
        ("/api/v2/rag/search", {"query": "hi", "extra": 1}),
        ("/api/v2/rag/ask?foo=1", {"question": "hi"}),
        ("/api/v2/rag/ask", {"question": "   "}),
        ("/api/v2/rag/ask", {"question": "hi", "top_k": 11}),
        ("/api/v2/rag/ask", {"question": "hi", "extra": 1}),
    ],
)
def test_rag_endpoints_reject_invalid_payloads_with_sanitized_422(
    client, auth, path, payload
):
    """未知查询参数、越界参数与额外字段均返回脱敏 422（不含 input 字段）。"""
    resp = client.post(path, headers=auth, json=payload)
    assert resp.status_code == 422
    assert all("input" not in err for err in resp.json()["detail"])


# =====================================================================
# 3. 笔记向量化入库、版本切换与删笔记防幽灵清理
# =====================================================================


def test_note_index_lifecycle_and_delete_cleanup(
    client, auth, account, db_session, fake_embeddings
):
    """覆盖首次入库、未改跳过（0 次 API）、修改切版本清旧块、跨用户 404 与删笔记连根清理。"""
    note = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "PostgreSQL 事务", "content": "默认隔离级别是 Read Committed。"},
    ).json()
    note_id = note["note_id"]

    # 跨用户不能给他人笔记建索引
    _, other_auth = account()
    assert client.post(f"/api/v2/notes/{note_id}/index", headers=other_auth).status_code == 404

    # 1. 首次入库 -> indexed, active_version=1
    r1 = client.post(f"/api/v2/notes/{note_id}/index", headers=auth)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["status"] == "indexed"
    assert d1["active_version"] == 1
    assert d1["chunk_count"] == 1
    assert len(fake_embeddings) == 1

    # 2. 未改再入库 -> skipped, 0 次额外 Embedding 调用
    r2 = client.post(f"/api/v2/notes/{note_id}/index", headers=auth)
    assert r2.status_code == 200
    assert r2.json()["status"] == "skipped"
    assert r2.json()["active_version"] == 1
    assert len(fake_embeddings) == 1

    # 3. 修改正文后重新入库 -> updated, active_version=2 且旧版本切片已彻底删除
    assert (
        client.patch(
            f"/api/v2/notes/{note_id}",
            headers=auth,
            json={"content": "手冲咖啡建议水温 92 度，闷蒸 30 秒。"},
        ).status_code
        == 200
    )
    r3 = client.post(f"/api/v2/notes/{note_id}/index", headers=auth)
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["status"] == "updated"
    assert d3["active_version"] == 2
    assert d3["document_id"] == d1["document_id"]
    assert len(fake_embeddings) == 2

    chunks = db_session.scalars(
        select(DocumentChunk).where(DocumentChunk.document_id == d1["document_id"])
    ).all()
    assert len(chunks) == 1
    assert chunks[0].version == 2

    # 4. 删除笔记同事务清理 Document 及级联清理 DocumentChunk，绝无幽灵切片
    assert client.delete(f"/api/v2/notes/{note_id}", headers=auth).status_code == 204
    assert db_session.get(Document, d1["document_id"]) is None
    assert (
        db_session.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == d1["document_id"])
        ).all()
        == []
    )


# =====================================================================
# 4. 纯语义检索接口：SQL 强隔离下推、版本/模型闸门与 min_score
# =====================================================================


def test_rag_search_sql_isolation_version_model_and_min_score(
    client, auth, account, db_session, fake_embeddings
):
    """验证 SQL 层四道闸门（用户隔离/生效版本/同模型/min_score）与隐藏 user_id。"""
    # Alice 入库两篇笔记：数据库 (1,0) 与 番茄炒蛋 (0,1)
    n_db = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "PostgreSQL 事务隔离", "content": "PostgreSQL 默认 Read Committed 防脏读。"},
    ).json()
    n_food = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "番茄炒蛋食谱", "content": "鸡蛋打散滑炒，番茄出汁合炒。"},
    ).json()
    doc_db = client.post(f"/api/v2/notes/{n_db['note_id']}/index", headers=auth).json()
    assert client.post(f"/api/v2/notes/{n_food['note_id']}/index", headers=auth).status_code == 200

    # Bob 入库一条与数据库查询完全重合 (1,0) 的绝密笔记
    _, bob_auth = account()
    n_bob = client.post(
        "/api/v2/notes",
        headers=bob_auth,
        json={"title": "Bob 绝密数据库笔记", "content": "数据库防脏读绝密方案。"},
    ).json()
    assert client.post(f"/api/v2/notes/{n_bob['note_id']}/index", headers=bob_auth).status_code == 200

    # 人工往 Alice 的 doc_db 下塞两条非法干扰切片（同方向 (1,0) 满分干扰）：
    # 1) 旧版本幽灵切片（version=99 != active_version=1）
    # 2) 其他模型切片（embedding_model="other-model"）
    db_doc = db_session.get(Document, doc_db["document_id"])
    assert db_doc is not None
    db_session.add_all(
        [
            DocumentChunk(
                document_id=db_doc.id,
                user_id=db_doc.user_id,
                version=99,
                chunk_index=0,
                content="不应被搜出的非生效版本切片",
                embedding_model=TEST_EMBEDDING_MODEL,
                embedding=_make_unit_vector(1.0, 0.0),
            ),
            DocumentChunk(
                document_id=db_doc.id,
                user_id=db_doc.user_id,
                version=1,
                chunk_index=99,
                content="不应被搜出的跨模型切片",
                embedding_model="other-embedding-model",
                embedding=_make_unit_vector(1.0, 0.0),
            ),
        ]
    )
    db_session.commit()

    # 无门槛查询：只返回 Alice 的 2 条合法切片（0 条 Bob、0 条非生效版本、0 条跨模型）
    r_all = client.post(
        "/api/v2/rag/search",
        headers=auth,
        json={"query": "  数据库怎么防脏读  ", "top_k": 5},
    )
    assert r_all.status_code == 200
    body_all = r_all.json()
    assert body_all["query"] == "数据库怎么防脏读"
    assert len(body_all["items"]) == 2
    assert [item["source_id"] for item in body_all["items"]] == [
        n_db["note_id"],
        n_food["note_id"],
    ]
    assert body_all["items"][0]["score"] == pytest.approx(1.0, abs=1e-5)
    assert body_all["items"][1]["score"] == pytest.approx(0.0, abs=1e-5)
    assert all("user_id" not in item for item in body_all["items"])

    # min_score=0.5 门槛：精准拦掉 0.0 分的番茄炒蛋，仅留 1 条
    r_filtered = client.post(
        "/api/v2/rag/search",
        headers=auth,
        json={"query": "数据库怎么防脏读", "top_k": 5, "min_score": 0.5},
    )
    assert r_filtered.status_code == 200
    assert len(r_filtered.json()["items"]) == 1
    assert r_filtered.json()["items"][0]["source_id"] == n_db["note_id"]


# =====================================================================
# 5. RAG 问答接口：短路拒答、白名单回绑、防伪造降级、重试、配额与 502
# =====================================================================


def test_rag_ask_short_circuit_when_no_chunks(
    client, auth, fake_embeddings, monkeypatch
):
    """知识库零命中时直接短路拒答：attempts=0、零 LLM 调用、零账单。"""

    def _should_not_call_llm(*args, **kwargs):
        raise AssertionError("0 命中不应调用聊天 LLM")

    monkeypatch.setattr(rag_router, "generate_chat_reply", _should_not_call_llm)

    resp = client.post("/api/v2/rag/ask", headers=auth, json={"question": "我写了啥笔记"})
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "question": "我写了啥笔记",
        "answered": False,
        "answer": RAG_NO_EVIDENCE_ANSWER,
        "citations": [],
        "attempts": 0,
    }
    assert client.get("/api/v2/llm-logs", headers=auth).json()["items"] == []


def test_rag_ask_trusted_citations_dedup_downgrade_and_false_guard(
    client, auth, fake_embeddings, monkeypatch
):
    """覆盖可信引用白名单过滤/去重、嘴硬无有效引用强制降级、拒答强制清引用与逐次记账。"""
    note = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "PG 隔离笔记", "content": "PostgreSQL 默认隔离级别是 Read Committed。"},
    ).json()
    assert client.post(f"/api/v2/notes/{note['note_id']}/index", headers=auth).status_code == 200

    # 先拿到真实 chunk_id
    search_items = client.post(
        "/api/v2/rag/search", headers=auth, json={"query": "PostgreSQL 隔离"}
    ).json()["items"]
    real_chunk_id = search_items[0]["chunk_id"]

    # 场景 A：模型返回合法 ID + 伪造 ID + 重复 ID -> 剔除伪造、去重保序并回绑真实标题/正文
    monkeypatch.setattr(
        rag_router,
        "generate_chat_reply",
        lambda messages, response_format=None: LlmReply(
            content=json.dumps(
                {
                    "answered": True,
                    "answer": "PostgreSQL 默认使用 Read Committed。",
                    "cited_chunk_ids": [real_chunk_id, "bogus-id", real_chunk_id],
                },
                ensure_ascii=False,
            ),
            req_model="mock-llm",
            res_model="mock-llm",
            finish_reason="stop",
            prompt_tokens=20,
            completion_tokens=15,
            latency_ms=12,
        ),
    )
    r_ok = client.post("/api/v2/rag/ask", headers=auth, json={"question": "PostgreSQL 默认隔离级别"})
    assert r_ok.status_code == 200
    d_ok = r_ok.json()
    assert d_ok["answered"] is True
    assert d_ok["attempts"] == 1
    assert [c["chunk_id"] for c in d_ok["citations"]] == [real_chunk_id]
    assert d_ok["citations"][0]["title"] == "PG 隔离笔记"
    assert "user_id" not in d_ok["citations"][0]

    # 场景 B：模型嘴硬 answered=True 但全编假 ID -> 服务端强制降级为拒答并换回兜底文案
    monkeypatch.setattr(
        rag_router,
        "generate_chat_reply",
        lambda messages, response_format=None: LlmReply(
            content=json.dumps(
                {
                    "answered": True,
                    "answer": "这是我凭记忆编的答案",
                    "cited_chunk_ids": ["fake-only-id"],
                },
                ensure_ascii=False,
            ),
            req_model="mock-llm",
            res_model="mock-llm",
            finish_reason="stop",
            prompt_tokens=20,
            completion_tokens=15,
            latency_ms=10,
        ),
    )
    r_deg = client.post("/api/v2/rag/ask", headers=auth, json={"question": "PostgreSQL 默认隔离级别"})
    assert r_deg.status_code == 200
    d_deg = r_deg.json()
    assert d_deg["answered"] is False
    assert d_deg["answer"] == RAG_NO_EVIDENCE_ANSWER
    assert d_deg["citations"] == []

    # 场景 C：模型 answered=False 却手滑塞了真实 ID -> 保留模型拒答说明且强制清空 citations
    monkeypatch.setattr(
        rag_router,
        "generate_chat_reply",
        lambda messages, response_format=None: LlmReply(
            content=json.dumps(
                {
                    "answered": False,
                    "answer": "现有笔记没有提到这个细节。",
                    "cited_chunk_ids": [real_chunk_id],
                },
                ensure_ascii=False,
            ),
            req_model="mock-llm",
            res_model="mock-llm",
            finish_reason="stop",
            prompt_tokens=20,
            completion_tokens=12,
            latency_ms=8,
        ),
    )
    r_false = client.post("/api/v2/rag/ask", headers=auth, json={"question": "PostgreSQL 默认隔离级别"})
    assert r_false.status_code == 200
    d_false = r_false.json()
    assert d_false["answered"] is False
    assert d_false["answer"] == "现有笔记没有提到这个细节。"
    assert d_false["citations"] == []

    # 3 次真实模型调用应精确记录 3 笔 ok 账单
    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 3
    assert all(log["status"] == "ok" for log in logs)


def test_rag_ask_validation_retry_and_error_logging(
    client, auth, fake_embeddings, monkeypatch
):
    """首次输出未通过 Pydantic 严格校验时记 1 笔 error 账单并回传报错自纠，第 2 次成功。"""
    note = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "PG 笔记", "content": "PostgreSQL 支持 MVCC。"},
    ).json()
    assert client.post(f"/api/v2/notes/{note['note_id']}/index", headers=auth).status_code == 200
    real_chunk_id = client.post(
        "/api/v2/rag/search", headers=auth, json={"query": "PostgreSQL"}
    ).json()["items"][0]["chunk_id"]

    replies = iter(
        [
            # 第 1 次：answered 给了字符串 "yes"，触发 strict=True 校验失败
            LlmReply(
                content=json.dumps(
                    {"answered": "yes", "answer": "支持 MVCC", "cited_chunk_ids": [real_chunk_id]},
                    ensure_ascii=False,
                ),
                req_model="mock-llm",
                res_model="mock-llm",
                finish_reason="stop",
                prompt_tokens=15,
                completion_tokens=10,
                latency_ms=9,
            ),
            # 第 2 次：按报错自纠成功
            LlmReply(
                content=json.dumps(
                    {"answered": True, "answer": "支持 MVCC", "cited_chunk_ids": [real_chunk_id]},
                    ensure_ascii=False,
                ),
                req_model="mock-llm",
                res_model="mock-llm",
                finish_reason="stop",
                prompt_tokens=30,
                completion_tokens=10,
                latency_ms=11,
            ),
        ]
    )
    monkeypatch.setattr(
        rag_router, "generate_chat_reply", lambda messages, response_format=None: next(replies)
    )

    resp = client.post("/api/v2/rag/ask", headers=auth, json={"question": "PostgreSQL 支持什么"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["answered"] is True
    assert body["attempts"] == 2
    assert [c["chunk_id"] for c in body["citations"]] == [real_chunk_id]

    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 2
    assert {log["status"] for log in logs} == {"ok", "error"}


def test_rag_ask_daily_quota_blocks_before_embedding_and_llm(
    client, auth, db_session, fake_embeddings, monkeypatch
):
    """当日 LLM 配额耗尽时入口即返 429，既不调 Embedding 也不调 LLM。"""
    me = client.get("/api/v2/users/me", headers=auth).json()
    db_session.add_all(
        [
            LlmCallLog(
                user_id=me["id"],
                req_model="mock-llm",
                status="ok",
                latency_ms=1,
            )
            for _ in range(DEFAULT_DAILY_LLM_CALL_LIMIT)
        ]
    )
    db_session.commit()

    def _should_not_call_llm(*args, **kwargs):
        raise AssertionError("配额超限不应调用 LLM")

    monkeypatch.setattr(rag_router, "generate_chat_reply", _should_not_call_llm)

    resp = client.post("/api/v2/rag/ask", headers=auth, json={"question": "测试配额拦截"})
    assert resp.status_code == 429
    assert fake_embeddings == []


def test_rag_upstream_errors_map_to_502(client, auth, fake_embeddings, monkeypatch):
    """上游 Embedding 或 LLM 网关故障统一返回 502，且 LLM 失败落 error 账单。"""
    # 1. /rag/search 上游 Embedding 故障 -> 502
    def _boom_embed(*args, **kwargs):
        raise RuntimeError("embedding gateway down")

    monkeypatch.setattr(rag_service, "embed_texts", _boom_embed)
    assert client.post("/api/v2/rag/search", headers=auth, json={"query": "hello"}).status_code == 502
    assert client.post("/api/v2/rag/ask", headers=auth, json={"question": "hello"}).status_code == 502

    # 2. 恢复 Embedding，验证 /rag/ask 上游 LLM 故障 -> 502 且落 1 笔 error 账单
    monkeypatch.setattr(
        rag_service,
        "embed_texts",
        lambda texts, *, model=None: [_semantic_stub_vector(t) for t in texts],
    )
    note = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "PG", "content": "PostgreSQL 事务"},
    ).json()
    assert client.post(f"/api/v2/notes/{note['note_id']}/index", headers=auth).status_code == 200

    def _boom_llm(*args, **kwargs):
        raise RuntimeError("llm timeout")

    monkeypatch.setattr(rag_router, "generate_chat_reply", _boom_llm)
    assert client.post("/api/v2/rag/ask", headers=auth, json={"question": "PostgreSQL"}).status_code == 502

    logs = client.get("/api/v2/llm-logs", headers=auth).json()["items"]
    assert len(logs) == 1
    assert logs[0]["status"] == "error"
    assert "RuntimeError" in (logs[0]["error_message"] or "")
