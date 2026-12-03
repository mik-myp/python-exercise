"""书架记录 CRUD、共享书目复用、严格评分/日期校验、MISSING 更新与标签多对多关联测试。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import Book, BookshelfEntry, EntryTag


def test_shared_book_reuse_and_duplicate_entry_conflict(client, auth, account, db_connection):
    """不同用户添加同一本书复用同一条 books 记录；同一用户重复添加返回 409。"""
    _, other_auth = account()

    first = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "  三体  ", "author": "  刘慈欣  "},
    )
    assert first.status_code == 201
    e1 = first.json()
    assert e1["book"]["title"] == "三体"
    assert e1["book"]["author"] == "刘慈欣"
    assert e1["status"] == "want"
    assert e1["tags"] == []

    # 1. 同一用户再次添加同一本书返 409
    dup = client.post(
        "/api/v2/entries", headers=auth, json={"title": "三体", "author": "刘慈欣"}
    )
    assert dup.status_code == 409

    # 2. 另一用户添加同一本书，复用同一个 book_id
    second = client.post(
        "/api/v2/entries",
        headers=other_auth,
        json={"title": "三体", "author": "刘慈欣", "status": "reading", "rating": 5},
    )
    assert second.status_code == 201
    assert second.json()["book"]["book_id"] == e1["book"]["book_id"]

    # 3. 删除用户 A 的书架记录，不删除共享书目 books
    assert client.delete(f"/api/v2/entries/{e1['entry_id']}", headers=auth).status_code == 204
    assert db_connection.scalar(
        select(Book.id).where(Book.id == e1["book"]["book_id"])
    ) == e1["book"]["book_id"]


@pytest.mark.parametrize("bad_rating", ["5", True, False, 4.5, 0, 6])
def test_strict_rating_validation(client, auth, entry, bad_rating):
    """rating 必须是 1～5 严格 JSON 整数，拒绝字符串、布尔、小数与越界值。"""
    assert client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": "评分测试", "author": "作者", "rating": bad_rating},
    ).status_code == 422
    assert client.patch(
        f"/api/v2/entries/{entry['entry_id']}",
        headers=auth,
        json={"rating": bad_rating},
    ).status_code == 422


def test_entry_patch_missing_dates_and_updated_at(client, auth, db_connection):
    """验证空/同值 PATCH 不改 updated_at、合并原值日期校验与显式 null 清空。"""
    created = client.post(
        "/api/v2/entries",
        headers=auth,
        json={
            "title": "时间边界",
            "author": "作者",
            "status": "reading",
            "rating": 4,
            "started_at": "2026-11-01",
            "finished_at": "2026-11-15",
        },
    ).json()
    path = f"/api/v2/entries/{created['entry_id']}"

    # 1. 把时间戳调早，便于断言 updated_at 是否发生变化
    old_time = datetime(2026, 1, 1, 10, 0, 0, tzinfo=UTC)
    db_connection.execute(
        update(BookshelfEntry)
        .where(BookshelfEntry.id == created["entry_id"])
        .values(created_at=old_time, updated_at=old_time)
    )
    baseline = client.get(path, headers=auth).json()

    # 2. 空 PATCH 与传相同值均不刷新 updated_at
    assert client.patch(path, headers=auth, json={}).json()["updated_at"] == baseline["updated_at"]
    assert client.patch(path, headers=auth, json={"rating": 4}).json()["updated_at"] == baseline["updated_at"]

    # 3. 仅改 started_at 晚于原 finished_at 返回数组格式 422，且记录保持原样
    bad_date = client.patch(path, headers=auth, json={"started_at": "2026-11-16"})
    assert bad_date.status_code == 422
    assert isinstance(bad_date.json()["detail"], list)
    assert client.get(path, headers=auth).json()["started_at"] == "2026-11-01"

    # 4. 显式传 null 清空评分与日期，并刷新 updated_at
    cleared = client.patch(
        path,
        headers=auth,
        json={"rating": None, "started_at": None, "finished_at": None},
    )
    assert cleared.status_code == 200
    body = cleared.json()
    assert body["rating"] is None
    assert body["started_at"] is None
    assert body["finished_at"] is None
    assert body["updated_at"] != baseline["updated_at"]

    # 5. status 显式传 null 或传入未知字段 title 均返回 422
    assert client.patch(path, headers=auth, json={"status": None}).status_code == 422
    assert client.patch(path, headers=auth, json={"title": "不能改书名"}).status_code == 422


def test_entry_tag_attach_detach_and_ownership(client, auth, entry, tag, account, db_connection):
    """验证书架与标签多对多关联、重复关联 409、双归属 404 及删记录级联清理。"""
    link_path = f"/api/v2/entries/{entry['entry_id']}/tags/{tag['tag_id']}"
    entry_path = f"/api/v2/entries/{entry['entry_id']}"

    # 1. 关联成功返 204，重复关联返 409，详情中能查到该标签
    assert client.put(link_path, headers=auth).status_code == 204
    assert client.put(link_path, headers=auth).status_code == 409
    assert [t["tag_id"] for t in client.get(entry_path, headers=auth).json()["tags"]] == [tag["tag_id"]]

    # 2. 跨用户拼接（本人书架 + 他人标签 / 他人书架 + 本人标签）均返回 404
    _, other_auth = account()
    other_tag = client.post("/api/v2/tags", headers=other_auth, json={"name": "他人标签"}).json()
    assert client.put(
        f"/api/v2/entries/{entry['entry_id']}/tags/{other_tag['tag_id']}", headers=auth
    ).status_code == 404
    assert client.put(link_path, headers=other_auth).status_code == 404

    # 3. 解除关联返 204，再解绑返 404；重新关联后删书架记录自动级联清 entry_tags
    assert client.delete(link_path, headers=auth).status_code == 204
    assert client.delete(link_path, headers=auth).status_code == 404

    assert client.put(link_path, headers=auth).status_code == 204
    assert client.delete(entry_path, headers=auth).status_code == 204
    assert db_connection.scalar(
        select(EntryTag.entry_id).where(EntryTag.entry_id == entry["entry_id"])
    ) is None
    assert client.get("/api/v2/tags", headers=auth).json()[0]["tag_id"] == tag["tag_id"]
