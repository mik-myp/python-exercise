"""书架 CRUD、共享书目、局部更新与标签双归属。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import Book, BookshelfEntry, EntryTag, Tag


def test_entry_lifecycle_shared_book_and_duplicate(
    client, auth, account, db_connection
):
    """两人复用同一书目，同一人重复添加回滚后仍可继续写入。"""
    data = {"title": " 共享书目 ", "author": " 作者 "}
    created = client.post("/api/v2/entries", headers=auth, json=data)
    assert created.status_code == 201
    item = created.json()
    assert set(item) == {
        "entry_id",
        "book",
        "status",
        "rating",
        "started_at",
        "finished_at",
        "tags",
        "created_at",
        "updated_at",
    }
    assert item["book"]["title"] == "共享书目" and item["book"]["author"] == "作者"
    assert item["status"] == "want" and item["tags"] == [] and item["rating"] is None
    assert datetime.fromisoformat(item["created_at"]).utcoffset().total_seconds() == 0
    assert client.post("/api/v2/entries", headers=auth, json=data).status_code == 409
    _, other = account()
    shared = client.post("/api/v2/entries", headers=other, json=data)
    assert shared.status_code == 201
    assert shared.json()["book"]["book_id"] == item["book"]["book_id"]
    assert shared.json()["entry_id"] != item["entry_id"]
    path = f"/api/v2/entries/{item['entry_id']}"
    assert client.get(path, headers=auth).json() == item
    deleted = client.delete(path, headers=auth)
    assert deleted.status_code == 204 and deleted.content == b""
    assert client.get(path, headers=auth).status_code == 404
    assert (
        client.get(
            f"/api/v2/entries/{shared.json()['entry_id']}", headers=other
        ).status_code
        == 200
    )
    assert (
        db_connection.scalar(select(Book.id).where(Book.id == item["book"]["book_id"]))
        is not None
    )


def test_patch_only_real_changes_and_null_clearing(client, auth, entry, db_connection):
    """省略、同值不更新时间；显式 null 清空可空字段。"""
    path = f"/api/v2/entries/{entry['entry_id']}"
    old = datetime(2020, 1, 1, tzinfo=UTC)
    db_connection.execute(
        update(BookshelfEntry)
        .where(BookshelfEntry.id == entry["entry_id"])
        .values(updated_at=old)
    )
    original = client.get(path, headers=auth).json()
    assert client.patch(path, headers=auth, json={}).json() == original
    assert (
        client.patch(path, headers=auth, json={"status": "want", "rating": None}).json()
        == original
    )
    values = {
        "status": "finished",
        "rating": 5,
        "started_at": "2026-11-01",
        "finished_at": "2026-11-02",
    }
    changed = client.patch(path, headers=auth, json=values)
    assert changed.status_code == 200
    result = changed.json()
    assert all(result[k] == v for k, v in values.items())
    assert result["updated_at"] != original["updated_at"]
    assert result["created_at"] == original["created_at"]
    assert (
        client.patch(path, headers=auth, json=values).json()["updated_at"]
        == result["updated_at"]
    )
    cleared = client.patch(
        path,
        headers=auth,
        json={"rating": None, "started_at": None, "finished_at": None},
    ).json()
    assert all(cleared[k] is None for k in ("rating", "started_at", "finished_at"))
    assert cleared["status"] == "finished"


def test_patch_merged_date_validation_does_not_write(client, auth, entry):
    """只改一端日期时也必须与数据库已有另一端一起校验。"""
    path = f"/api/v2/entries/{entry['entry_id']}"
    before = client.patch(
        path,
        headers=auth,
        json={"started_at": "2026-11-01", "finished_at": "2026-11-02"},
    ).json()
    for body in ({"started_at": "2026-11-03"}, {"finished_at": "2026-10-31"}):
        response = client.patch(path, headers=auth, json=body)
        assert response.status_code == 422
        assert isinstance(response.json()["detail"], list)
        assert client.get(path, headers=auth).json() == before


@pytest.mark.parametrize(
    "body",
    [
        {"rating": True},
        {"rating": "5"},
        {"rating": 3.0},
        {"rating": 0},
        {"rating": 6},
        {"status": None},
        {"status": "unknown"},
        {"started_at": "not-a-date"},
        {"book_id": "forged"},
        {"user_id": "forged"},
    ],
)
def test_entry_create_and_patch_validation(client, auth, entry, body):
    """拒绝评分隐式转换、非法状态和服务端归属字段。"""
    response = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "新书", "author": "作者", **body},
    )
    assert response.status_code == 422
    assert (
        client.patch(
            f"/api/v2/entries/{entry['entry_id']}", headers=auth, json=body
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "body",
    [
        {"title": " "},
        {"title": "x" * 201},
        {"author": " "},
        {"author": "x" * 101},
        {"started_at": "2026-11-03", "finished_at": "2026-11-01"},
    ],
)
def test_entry_create_validation(client, auth, body):
    """书目长度、空白和新建日期顺序在写库前被拦截。"""
    assert (
        client.post(
            "/api/v2/entries",
            headers=auth,
            json={"title": "书", "author": "人", **body},
        ).status_code
        == 422
    )


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_entry_ownership_and_invalid_ids(client, auth, entry, account, method):
    """详情、修改和删除不会暴露其他用户的记录。"""
    _, other = account()
    for identifier, headers in ((entry["entry_id"], other), ("not-uuid", auth)):
        response = getattr(client, method)(
            f"/api/v2/entries/{identifier}",
            headers=headers,
            **({"json": {}} if method == "patch" else {}),
        )
        assert response.status_code == 404


def test_tag_link_lifecycle_and_timestamps(client, auth, entry, tag, db_connection):
    """关联与解除返回空正文、重复有明确错误，且不修改阅读更新时间。"""
    path = f"/api/v2/entries/{entry['entry_id']}"
    link = f"{path}/tags/{tag['tag_id']}"
    attached = client.put(link, headers=auth)
    assert attached.status_code == 204 and attached.content == b""
    assert client.put(link, headers=auth).status_code == 409
    detail = client.get(path, headers=auth).json()
    assert detail["tags"] == [tag] and detail["updated_at"] == entry["updated_at"]
    detached = client.delete(link, headers=auth)
    assert detached.status_code == 204 and detached.content == b""
    assert client.delete(link, headers=auth).status_code == 404
    assert client.get(path, headers=auth).json()["updated_at"] == entry["updated_at"]
    assert client.put(link, headers=auth).status_code == 204
    assert client.delete(path, headers=auth).status_code == 204
    assert (
        db_connection.scalar(
            select(EntryTag.entry_id).where(EntryTag.entry_id == entry["entry_id"])
        )
        is None
    )
    assert (
        db_connection.scalar(select(Tag.id).where(Tag.id == tag["tag_id"])) is not None
    )


@pytest.mark.parametrize("method", ["put", "delete"])
def test_tag_link_both_sides_must_belong_to_user(
    client, auth, entry, tag, account, method
):
    """拼接自己的书架与他人的标签、反向拼接都必须失败。"""
    _, other = account()
    other_entry = client.post(
        "/api/v2/entries", headers=other, json={"title": "别人的书", "author": "人"}
    ).json()
    other_tag = client.post(
        "/api/v2/tags", headers=other, json={"name": "别人的标签"}
    ).json()
    pairs = [
        (entry["entry_id"], other_tag["tag_id"]),
        (other_entry["entry_id"], tag["tag_id"]),
        ("bad-id", tag["tag_id"]),
        (entry["entry_id"], "bad-id"),
    ]
    for entry_id, tag_id in pairs:
        assert (
            getattr(client, method)(
                f"/api/v2/entries/{entry_id}/tags/{tag_id}", headers=auth
            ).status_code
            == 404
        )
