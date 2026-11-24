from collections.abc import Callable

from fastapi.testclient import TestClient


def test_entries_crud_and_user_isolation(
    client: TestClient,
    auth_headers_factory: Callable[[str, str], dict[str, str]],
) -> None:
    alice = auth_headers_factory("alice", "secret1234")
    bob = auth_headers_factory("bob", "secret1234")

    # 初始空书架
    assert client.get("/api/v1/entries", headers=alice).json() == []

    # 创建：两端空白清理、默认 status="want"、响应不含 user_id
    created = client.post(
        "/api/v1/entries",
        headers=alice,
        json={"title": "  Designing Data-Intensive Applications  ", "author": "  Martin Kleppmann  "},
    )
    assert created.status_code == 201
    entry = created.json()
    assert set(entry.keys()) == {"entry_id", "book", "status"}
    assert entry["book"] == {
        "title": "Designing Data-Intensive Applications",
        "author": "Martin Kleppmann",
    }
    assert entry["status"] == "want"

    # 同用户重复添加（即使 status 不同）返回 409
    dup = client.post(
        "/api/v1/entries",
        headers=alice,
        json={
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
            "status": "reading",
        },
    )
    assert dup.status_code == 409

    # 不同用户可添加同一本书
    bob_created = client.post(
        "/api/v1/entries",
        headers=bob,
        json={
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
        },
    )
    assert bob_created.status_code == 201

    # 同名不同作者允许添加，列表按 entry_id 升序
    second = client.post(
        "/api/v1/entries",
        headers=alice,
        json={
            "title": "Designing Data-Intensive Applications",
            "author": "Another Author",
            "status": "finished",
        },
    )
    assert second.status_code == 201
    listed = client.get("/api/v1/entries", headers=alice).json()
    assert len(listed) == 2
    assert [item["entry_id"] for item in listed] == sorted(item["entry_id"] for item in listed)

    # 跨用户读取/修改/删除一律返回 404（与不存在 ID 一致）
    alice_id = entry["entry_id"]
    assert client.get(f"/api/v1/entries/{alice_id}", headers=bob).status_code == 404
    assert client.patch(f"/api/v1/entries/{alice_id}", headers=bob, json={"status": "reading"}).status_code == 404
    assert client.delete(f"/api/v1/entries/{alice_id}", headers=bob).status_code == 404
    assert client.get("/api/v1/entries/not-a-uuid", headers=alice).status_code == 404

    # 删除成功返回 204 无正文，再次读取或删除返回 404
    deleted = client.delete(f"/api/v1/entries/{alice_id}", headers=alice)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/api/v1/entries/{alice_id}", headers=alice).status_code == 404
    assert client.delete(f"/api/v1/entries/{alice_id}", headers=alice).status_code == 404


def test_entry_patch_partial_update_missing_and_conflict(
    client: TestClient,
    auth_headers_factory: Callable[[str, str], dict[str, str]],
) -> None:
    alice = auth_headers_factory("alice", "secret1234")

    e1 = client.post(
        "/api/v1/entries",
        headers=alice,
        json={"title": "Book A", "author": "Author 1"},
    ).json()
    e2 = client.post(
        "/api/v1/entries",
        headers=alice,
        json={"title": "Book B", "author": "Author 2"},
    ).json()

    # 只改 status：保留原书名和作者，不触发自身重复冲突
    r1 = client.patch(
        f"/api/v1/entries/{e1['entry_id']}",
        headers=alice,
        json={"status": "reading"},
    )
    assert r1.status_code == 200
    assert r1.json() == {
        "entry_id": e1["entry_id"],
        "book": {"title": "Book A", "author": "Author 1"},
        "status": "reading",
    }

    # 空对象 {} 合法且保持现有值
    r2 = client.patch(f"/api/v1/entries/{e1['entry_id']}", headers=alice, json={})
    assert r2.status_code == 200
    assert r2.json()["status"] == "reading"

    # 显式 null、非法枚举、额外字段和未知查询参数均返回 422
    for payload in (
        {"status": None},
        {"title": None},
        {"title": "   "},
        {"status": "done"},
        {"entry_id": "hijack"},
    ):
        bad = client.patch(f"/api/v1/entries/{e1['entry_id']}", headers=alice, json=payload)
        assert bad.status_code == 422

    assert (
        client.patch(f"/api/v1/entries/{e1['entry_id']}?debug=1", headers=alice, json={}).status_code
        == 422
    )

    # 改为与另一条记录同名同作者返回 409，且不污染原记录
    conflict = client.patch(
        f"/api/v1/entries/{e1['entry_id']}",
        headers=alice,
        json={"title": "Book B", "author": "Author 2"},
    )
    assert conflict.status_code == 409

    after = client.get(f"/api/v1/entries/{e1['entry_id']}", headers=alice).json()
    assert after["book"] == {"title": "Book A", "author": "Author 1"}
    assert e2["book"] == {"title": "Book B", "author": "Author 2"}
