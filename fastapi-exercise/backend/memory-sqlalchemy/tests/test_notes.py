"""长篇读书笔记 CRUD、分页搜索、归属隔离、ON DELETE SET NULL 与数据库约束测试。"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import BookshelfEntry, ReadingNote


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("POST", "/api/v2/notes", {"title": "标题", "content": "正文"}),
        ("GET", "/api/v2/notes", None),
        ("GET", "/api/v2/notes/00000000-0000-0000-0000-000000000000", None),
        ("PATCH", "/api/v2/notes/00000000-0000-0000-0000-000000000000", {}),
        ("DELETE", "/api/v2/notes/00000000-0000-0000-0000-000000000000", None),
    ],
)
def test_notes_require_authentication(client, method, path, payload):
    """全部读书笔记接口未携带 Bearer Token 时应统一返回 401。"""
    response = client.request(method, path, json=payload)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_note_create_detail_and_ownership_isolation(client, auth, entry, account):
    """覆盖独立/关联创建、去空白、同名允许、详情查询与跨用户归属隔离。"""
    # 1. 创建独立笔记，验证自动去首尾空白且不泄露 user_id
    standalone = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "  独立随感  ", "content": "  第一段\n第二段  "},
    )
    assert standalone.status_code == 201
    n1 = standalone.json()
    assert set(n1) == {"note_id", "entry_id", "title", "content", "created_at", "updated_at"}
    assert n1["title"] == "独立随感"
    assert n1["content"] == "第一段\n第二段"
    assert n1["entry_id"] is None

    # 2. 创建关联自己书架记录的笔记，并确认同书架允许创建同名笔记
    linked = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "第一章笔记", "content": "初次阅读", "entry_id": entry["entry_id"]},
    )
    assert linked.status_code == 201
    n2 = linked.json()
    assert n2["entry_id"] == entry["entry_id"]

    duplicate_title = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "第一章笔记", "content": "二刷补充", "entry_id": entry["entry_id"]},
    )
    assert duplicate_title.status_code == 201
    assert duplicate_title.json()["note_id"] != n2["note_id"]

    # 3. 详情接口查自己返回 200；查不存在的 ID 返回 404
    detail = client.get(f"/api/v2/notes/{n2['note_id']}", headers=auth)
    assert detail.status_code == 200
    assert detail.json() == n2
    assert client.get("/api/v2/notes/00000000-0000-0000-0000-000000000000", headers=auth).status_code == 404

    # 4. 另一用户尝试关联本人书架或查看本人笔记时，统一返回 404
    _, other_auth = account()
    cross_create = client.post(
        "/api/v2/notes",
        headers=other_auth,
        json={"title": "越权关联", "content": "正文", "entry_id": entry["entry_id"]},
    )
    assert cross_create.status_code == 404
    assert client.get(f"/api/v2/notes/{n2['note_id']}", headers=other_auth).status_code == 404

    # 5. 传入不存在的 entry_id 同样返回 404
    missing_entry = client.post(
        "/api/v2/notes",
        headers=auth,
        json={
            "title": "无效书架",
            "content": "正文",
            "entry_id": "00000000-0000-0000-0000-000000000000",
        },
    )
    assert missing_entry.status_code == 404


def test_note_patch_missing_sentinel_rebind_and_updated_at(
    client, auth, entry, account, db_connection
):
    """验证 PATCH 局部更新、解绑/改绑书架、跨用户拦截及 updated_at 仅变化时刷新。"""
    created = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "初稿", "content": "原始内容", "entry_id": entry["entry_id"]},
    ).json()
    note_path = f"/api/v2/notes/{created['note_id']}"

    # 1. 把时间戳调早，便于精确区分 updated_at 是否被刷新
    old_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    db_connection.execute(
        update(ReadingNote)
        .where(ReadingNote.id == created["note_id"])
        .values(created_at=old_time, updated_at=old_time)
    )
    baseline = client.get(note_path, headers=auth).json()

    # 2. 空 PATCH 与传完全相同值均返回 200 且不刷新 updated_at
    empty_patch = client.patch(note_path, headers=auth, json={})
    assert empty_patch.status_code == 200
    assert empty_patch.json()["updated_at"] == baseline["updated_at"]

    same_patch = client.patch(
        note_path,
        headers=auth,
        json={"title": "  初稿  ", "content": "原始内容", "entry_id": entry["entry_id"]},
    )
    assert same_patch.status_code == 200
    assert same_patch.json()["updated_at"] == baseline["updated_at"]

    # 3. 仅修改标题时保留正文与 entry_id，并刷新 updated_at
    title_updated = client.patch(note_path, headers=auth, json={"title": " 修订版 "})
    assert title_updated.status_code == 200
    body = title_updated.json()
    assert body["title"] == "修订版"
    assert body["content"] == "原始内容"
    assert body["entry_id"] == entry["entry_id"]
    assert body["updated_at"] != baseline["updated_at"]

    # 4. 显式传 entry_id: null 解绑书架；再次传 null 不再刷新 updated_at
    unbound = client.patch(note_path, headers=auth, json={"entry_id": None})
    assert unbound.status_code == 200
    assert unbound.json()["entry_id"] is None
    unbound_updated_at = unbound.json()["updated_at"]

    db_connection.execute(
        update(ReadingNote)
        .where(ReadingNote.id == created["note_id"])
        .values(updated_at=old_time)
    )
    still_unbound = client.patch(note_path, headers=auth, json={"entry_id": None})
    assert still_unbound.status_code == 200
    assert still_unbound.json()["updated_at"] == baseline["updated_at"]
    assert unbound_updated_at != baseline["updated_at"]

    # 5. 改绑到自己另一条书架记录成功
    second_entry = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "第二本书", "author": "另一作者"},
    ).json()
    rebound = client.patch(
        note_path, headers=auth, json={"entry_id": second_entry["entry_id"]}
    )
    assert rebound.status_code == 200
    assert rebound.json()["entry_id"] == second_entry["entry_id"]

    # 6. 改绑到他人或不存在的书架记录返回 404，且原笔记保持不变；他人改本人笔记也返回 404
    _, other_auth = account()
    other_entry = client.post(
        "/api/v2/entries",
        headers=other_auth,
        json={"title": "他人的书", "author": "他人作者"},
    ).json()

    assert client.patch(note_path, headers=auth, json={"entry_id": other_entry["entry_id"]}).status_code == 404
    assert client.patch(note_path, headers=auth, json={"entry_id": "00000000-0000-0000-0000-000000000000"}).status_code == 404
    assert client.patch(note_path, headers=other_auth, json={"title": "越权修改"}).status_code == 404
    assert client.get(note_path, headers=auth).json()["entry_id"] == second_entry["entry_id"]


def test_note_delete_and_entry_delete_set_null(client, auth, entry, account, db_connection):
    """验证删除笔记不伤书架记录，以及删除书架记录触发 ON DELETE SET NULL 保留笔记。"""
    n1 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "待删除笔记", "content": "内容一", "entry_id": entry["entry_id"]},
    ).json()
    n2 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "保留笔记", "content": "内容二", "entry_id": entry["entry_id"]},
    ).json()

    # 1. 他人删除本人笔记返回 404
    _, other_auth = account()
    assert client.delete(f"/api/v2/notes/{n1['note_id']}", headers=other_auth).status_code == 404

    # 2. 本人删除笔记返回 204 空响应，再删返回 404，且关联的书架记录仍在
    deleted = client.delete(f"/api/v2/notes/{n1['note_id']}", headers=auth)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.delete(f"/api/v2/notes/{n1['note_id']}", headers=auth).status_code == 404
    assert db_connection.scalar(
        select(BookshelfEntry.id).where(BookshelfEntry.id == entry["entry_id"])
    ) == entry["entry_id"]

    # 3. 删除书架记录后，另一篇关联笔记仍存在，但 entry_id 已自动置空
    entry_deleted = client.delete(f"/api/v2/entries/{entry['entry_id']}", headers=auth)
    assert entry_deleted.status_code == 204

    after = client.get(f"/api/v2/notes/{n2['note_id']}", headers=auth)
    assert after.status_code == 200
    assert after.json()["entry_id"] is None
    assert after.json()["title"] == "保留笔记"


def test_notes_listing_pagination_filter_and_literal_search(
    client, auth, entry, account, db_connection
):
    """验证笔记列表分页、确定性排序、按书架筛选、跨用户隔离与字面搜索。"""
    # 1. 空列表返回 total=0
    empty = client.get("/api/v2/notes", headers=auth)
    assert empty.status_code == 200
    assert empty.json() == {"items": [], "total": 0, "offset": 0, "limit": 20}

    # 2. 构造多条笔记（含 % / _ 特殊字符、独立笔记与第二条书架记录）及另一用户干扰数据
    second_entry = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "沙丘", "author": "赫伯特"},
    ).json()
    _, other_auth = account()
    other_entry = client.post(
        "/api/v2/entries",
        headers=other_auth,
        json={"title": "他人的书", "author": "他人作者"},
    ).json()

    n1 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "增长率 100%", "content": "第一篇正文", "entry_id": entry["entry_id"]},
    ).json()
    n2 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "代码风格", "content": "偏好 snake_case 命名", "entry_id": entry["entry_id"]},
    ).json()
    n3 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "沙丘摘要", "content": "香料必须流动", "entry_id": second_entry["entry_id"]},
    ).json()
    n4 = client.post(
        "/api/v2/notes",
        headers=auth,
        json={"title": "独立随感", "content": "不挂书架的思考"},
    ).json()
    client.post(
        "/api/v2/notes",
        headers=other_auth,
        json={"title": "增长率 100%", "content": "他人的笔记", "entry_id": other_entry["entry_id"]},
    )

    # 3. 固定时间，验证倒序/升序与同时间戳按 id 升序次排序
    base_time = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)
    for note_id, delta in [
        (n1["note_id"], 0),
        (n2["note_id"], 10),
        (n3["note_id"], 10),
        (n4["note_id"], 20),
    ]:
        db_connection.execute(
            update(ReadingNote)
            .where(ReadingNote.id == note_id)
            .values(created_at=base_time + timedelta(seconds=delta))
        )

    mid_pair = sorted([n2["note_id"], n3["note_id"]])

    desc_resp = client.get("/api/v2/notes", headers=auth).json()
    assert desc_resp["total"] == 4
    assert [x["note_id"] for x in desc_resp["items"]] == [
        n4["note_id"],
        mid_pair[0],
        mid_pair[1],
        n1["note_id"],
    ]

    asc_resp = client.get("/api/v2/notes?sort=created_at_asc", headers=auth).json()
    assert [x["note_id"] for x in asc_resp["items"]] == [
        n1["note_id"],
        mid_pair[0],
        mid_pair[1],
        n4["note_id"],
    ]

    # 4. 分页 offset/limit 不影响过滤后的 total
    paged = client.get("/api/v2/notes?offset=1&limit=2", headers=auth).json()
    assert paged["total"] == 4
    assert paged["offset"] == 1
    assert paged["limit"] == 2
    assert [x["note_id"] for x in paged["items"]] == mid_pair

    # 5. 按 entry_id 筛选及跨用户/不存在书架 404
    by_entry = client.get(f"/api/v2/notes?entry_id={entry['entry_id']}", headers=auth)
    assert by_entry.status_code == 200
    assert by_entry.json()["total"] == 2
    assert {x["note_id"] for x in by_entry.json()["items"]} == {n1["note_id"], n2["note_id"]}

    assert client.get(f"/api/v2/notes?entry_id={other_entry['entry_id']}", headers=auth).status_code == 404
    assert client.get("/api/v2/notes?entry_id=00000000-0000-0000-0000-000000000000", headers=auth).status_code == 404

    # 6. 字面搜索 %、_、正文关键词及 entry_id + q 联合筛选
    pct = client.get("/api/v2/notes", headers=auth, params={"q": "%"}).json()
    assert pct["total"] == 1 and pct["items"][0]["note_id"] == n1["note_id"]

    underscore = client.get("/api/v2/notes", headers=auth, params={"q": "_"}).json()
    assert underscore["total"] == 1 and underscore["items"][0]["note_id"] == n2["note_id"]

    content_hit = client.get("/api/v2/notes", headers=auth, params={"q": "香料"}).json()
    assert content_hit["total"] == 1 and content_hit["items"][0]["note_id"] == n3["note_id"]

    combined_miss = client.get(
        "/api/v2/notes", headers=auth, params={"entry_id": entry["entry_id"], "q": "香料"}
    ).json()
    assert combined_miss["total"] == 0 and combined_miss["items"] == []


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "", "content": "正文"},
        {"title": "   ", "content": "正文"},
        {"title": "x" * 201, "content": "正文"},
        {"title": "标题", "content": ""},
        {"title": "标题", "content": "   "},
        {"title": "标题", "content": "正文", "extra": 1},
    ],
)
def test_note_create_validation(client, auth, payload):
    """创建笔记接口应拒绝空白标题/正文、超长标题与未知字段。"""
    assert client.post("/api/v2/notes", headers=auth, json=payload).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"title": None},
        {"content": None},
        {"title": "   "},
        {"content": "   "},
        {"title": "x" * 201},
        {"unknown": "x"},
    ],
)
def test_note_patch_validation(client, auth, payload):
    """局部更新接口应拒绝 title/content 传 null、纯空白、超长与未知字段。"""
    created = client.post(
        "/api/v2/notes", headers=auth, json={"title": "标题", "content": "正文"}
    ).json()
    resp = client.patch(
        f"/api/v2/notes/{created['note_id']}", headers=auth, json=payload
    )
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"limit": 0},
        {"limit": 101},
        {"q": "   "},
        {"sort": "invalid"},
        {"unknown": "1"},
    ],
)
def test_note_list_query_validation(client, auth, params):
    """列表接口应拒绝越界分页、纯空白搜索词、非法排序与未知查询参数。"""
    assert client.get("/api/v2/notes", headers=auth, params=params).status_code == 422


@pytest.mark.parametrize(
    ("title", "content"),
    [
        ("", "非空正文"),
        ("非空标题", ""),
    ],
)
def test_reading_note_database_check_constraints(account, db_connection, title, content):
    """绕过接口直写空标题或空正文时，数据库 CHECK 约束应兜底拒绝。"""
    user, _ = account()
    with Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as db:
        db.add(ReadingNote(user_id=user["id"], title=title, content=content))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
