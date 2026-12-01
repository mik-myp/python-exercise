"""书架 CRUD、共享书目复用、部分更新（MISSING 哨兵）与标签双归属校验测试。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import Book, BookshelfEntry, EntryTag, Tag


def test_entry_lifecycle_shared_book_and_duplicate(
    client, auth, account, db_connection
):
    """多用户共享同一书目；同一人重复添加转 409；删除记录不伤共享书目。"""
    payload = {"title": " 共享书目 ", "author": " 作者 "}

    # 1. 添加书架记录：验证返回字段集合、去空白、默认值与 UTC 时间
    created = client.post("/api/v2/entries", headers=auth, json=payload)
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
    assert item["book"]["title"] == "共享书目"
    assert item["book"]["author"] == "作者"
    assert item["status"] == "want"
    assert item["rating"] is None
    assert item["tags"] == []
    assert datetime.fromisoformat(item["created_at"]).utcoffset().total_seconds() == 0

    # 2. 同一用户重复添加同一本书应返回 409
    duplicate = client.post("/api/v2/entries", headers=auth, json=payload)
    assert duplicate.status_code == 409

    # 3. 另一用户添加同一本书：应复用同一条 book_id，但生成独立的 entry_id
    _, other_auth = account()
    shared = client.post("/api/v2/entries", headers=other_auth, json=payload)
    assert shared.status_code == 201
    assert shared.json()["book"]["book_id"] == item["book"]["book_id"]
    assert shared.json()["entry_id"] != item["entry_id"]

    # 4. 详情与删除：删掉自己的书架记录后，他人记录和共享书目均保持完好
    entry_path = f"/api/v2/entries/{item['entry_id']}"
    assert client.get(entry_path, headers=auth).json() == item

    deleted = client.delete(entry_path, headers=auth)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(entry_path, headers=auth).status_code == 404

    other_detail = client.get(
        f"/api/v2/entries/{shared.json()['entry_id']}", headers=other_auth
    )
    assert other_detail.status_code == 200

    shared_book = db_connection.scalar(
        select(Book.id).where(Book.id == item["book"]["book_id"])
    )
    assert shared_book is not None


def test_patch_only_real_changes_and_null_clearing(client, auth, entry, db_connection):
    """省略字段与同值提交不推进 updated_at；显式传 null 才清空可空字段。"""
    entry_path = f"/api/v2/entries/{entry['entry_id']}"

    # 1. 把 updated_at 调到一个历史时间，方便观察真实变化
    db_connection.execute(
        update(BookshelfEntry)
        .where(BookshelfEntry.id == entry["entry_id"])
        .values(updated_at=datetime(2020, 1, 1, tzinfo=UTC))
    )
    original = client.get(entry_path, headers=auth).json()

    # 2. 空 JSON 或提交相同值都不应改写 updated_at
    assert client.patch(entry_path, headers=auth, json={}).json() == original
    same_value = client.patch(
        entry_path, headers=auth, json={"status": "want", "rating": None}
    )
    assert same_value.json() == original

    # 3. 写入真实变更：字段生效且 updated_at 推进，created_at 保持不变
    updates = {
        "status": "finished",
        "rating": 5,
        "started_at": "2026-11-01",
        "finished_at": "2026-11-02",
    }
    changed = client.patch(entry_path, headers=auth, json=updates)
    assert changed.status_code == 200

    updated_item = changed.json()
    for field, expected_value in updates.items():
        assert updated_item[field] == expected_value
    assert updated_item["updated_at"] != original["updated_at"]
    assert updated_item["created_at"] == original["created_at"]

    # 4. 重复提交完全相同的变更，updated_at 不再前进
    repeated = client.patch(entry_path, headers=auth, json=updates).json()
    assert repeated["updated_at"] == updated_item["updated_at"]

    # 5. 显式传 null 清空评分与日期，未提交的 status 保持原值
    cleared = client.patch(
        entry_path,
        headers=auth,
        json={"rating": None, "started_at": None, "finished_at": None},
    ).json()
    assert cleared["rating"] is None
    assert cleared["started_at"] is None
    assert cleared["finished_at"] is None
    assert cleared["status"] == "finished"


def test_patch_merged_date_validation_does_not_write(client, auth, entry):
    """部分更新只改一端日期时，必须与数据库已有另一端合并校验；失败返回数组 422 且不落库。"""
    entry_path = f"/api/v2/entries/{entry['entry_id']}"

    # 1. 先设置一组有效起止日期
    before = client.patch(
        entry_path,
        headers=auth,
        json={"started_at": "2026-11-01", "finished_at": "2026-11-02"},
    ).json()

    # 2. 分别单独修改开始或结束日期制造倒挂，均应被拒且原记录不被修改
    for invalid_patch in (
        {"started_at": "2026-11-03"},
        {"finished_at": "2026-10-31"},
    ):
        response = client.patch(entry_path, headers=auth, json=invalid_patch)
        assert response.status_code == 422
        assert isinstance(response.json()["detail"], list)
        assert client.get(entry_path, headers=auth).json() == before


@pytest.mark.parametrize(
    "invalid_fields",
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
def test_entry_create_and_patch_validation(client, auth, entry, invalid_fields):
    """新建与部分更新均拒绝评分隐式转换、非法状态和客户端伪造的归属字段。"""
    create_resp = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "新书", "author": "作者", **invalid_fields},
    )
    patch_resp = client.patch(
        f"/api/v2/entries/{entry['entry_id']}",
        headers=auth,
        json=invalid_fields,
    )

    assert create_resp.status_code == 422
    assert patch_resp.status_code == 422


@pytest.mark.parametrize(
    "invalid_fields",
    [
        {"title": " "},
        {"title": "x" * 201},
        {"author": " "},
        {"author": "x" * 101},
        {"started_at": "2026-11-03", "finished_at": "2026-11-01"},
    ],
)
def test_entry_create_validation(client, auth, invalid_fields):
    """新建书架记录时，空白或超长书名/作者以及倒挂日期均在模型层返回 422。"""
    response = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "书", "author": "人", **invalid_fields},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_entry_ownership_and_invalid_ids(client, auth, entry, account, method):
    """详情、修改与删除对他人记录和非法 ID 统一返回 404，避免暴露存在性。"""
    _, other_auth = account()

    for identifier, headers in ((entry["entry_id"], other_auth), ("not-uuid", auth)):
        request_fn = getattr(client, method)
        if method == "patch":
            response = request_fn(
                f"/api/v2/entries/{identifier}", headers=headers, json={}
            )
        else:
            response = request_fn(f"/api/v2/entries/{identifier}", headers=headers)
        assert response.status_code == 404


def test_tag_link_lifecycle_and_timestamps(client, auth, entry, tag, db_connection):
    """关联/解除标签返回 204 空响应、重复关联 409、解绑不改 updated_at，删记录仅清理关联。"""
    entry_path = f"/api/v2/entries/{entry['entry_id']}"
    link_path = f"{entry_path}/tags/{tag['tag_id']}"

    # 1. 关联标签：首次 204 空正文，重复关联 409，详情可见该标签且 updated_at 不变
    attached = client.put(link_path, headers=auth)
    assert attached.status_code == 204
    assert attached.content == b""
    assert client.put(link_path, headers=auth).status_code == 409

    detail = client.get(entry_path, headers=auth).json()
    assert detail["tags"] == [tag]
    assert detail["updated_at"] == entry["updated_at"]

    # 2. 解除关联：首次 204 空正文，再次解绑 404，updated_at 仍保持不变
    detached = client.delete(link_path, headers=auth)
    assert detached.status_code == 204
    assert detached.content == b""
    assert client.delete(link_path, headers=auth).status_code == 404
    assert client.get(entry_path, headers=auth).json()["updated_at"] == entry["updated_at"]

    # 3. 重新关联后删除整条书架记录：级联清除关联行，但标签本身保留
    assert client.put(link_path, headers=auth).status_code == 204
    assert client.delete(entry_path, headers=auth).status_code == 204

    remaining_link = db_connection.scalar(
        select(EntryTag.entry_id).where(EntryTag.entry_id == entry["entry_id"])
    )
    remaining_tag = db_connection.scalar(select(Tag.id).where(Tag.id == tag["tag_id"]))
    assert remaining_link is None
    assert remaining_tag is not None


@pytest.mark.parametrize("method", ["put", "delete"])
def test_tag_link_both_sides_must_belong_to_user(
    client, auth, entry, tag, account, method
):
    """关联与解除必须做双归属校验：禁止把自己的记录与他人标签（或反向）拼接。"""
    _, other_auth = account()
    other_entry = client.post(
        "/api/v2/entries",
        headers=other_auth,
        json={"title": "别人的书", "author": "人"},
    ).json()
    other_tag = client.post(
        "/api/v2/tags",
        headers=other_auth,
        json={"name": "别人的标签"},
    ).json()

    invalid_pairs = [
        (entry["entry_id"], other_tag["tag_id"]),
        (other_entry["entry_id"], tag["tag_id"]),
        ("bad-id", tag["tag_id"]),
        (entry["entry_id"], "bad-id"),
    ]
    request_fn = getattr(client, method)

    for entry_id, tag_id in invalid_pairs:
        response = request_fn(
            f"/api/v2/entries/{entry_id}/tags/{tag_id}", headers=auth
        )
        assert response.status_code == 404
