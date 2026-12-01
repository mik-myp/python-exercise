"""个人标签 CRUD、排序、冲突和归属隔离。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import EntryTag, Tag


def test_tag_lifecycle_and_conflict_rollback(client, auth, tag, db_connection):
    """创建、同名更新、重名回滚与删除都保持公开契约。"""
    path = f"/api/v2/tags/{tag['tag_id']}"
    assert set(tag) == {"tag_id", "name", "created_at"}
    assert client.patch(path, headers=auth, json={"name": tag["name"]}).json() == tag
    duplicate = client.post(
        "/api/v2/tags", headers=auth, json={"name": f" {tag['name']} "}
    )
    assert duplicate.status_code == 409
    second = client.post("/api/v2/tags", headers=auth, json={"name": "另一个"}).json()
    assert (
        client.patch(path, headers=auth, json={"name": second["name"]}).status_code
        == 409
    )
    changed = client.patch(path, headers=auth, json={"name": " 改名后 "})
    assert changed.status_code == 200
    assert changed.json() == {**tag, "name": "改名后"}
    deleted = client.delete(path, headers=auth)
    assert deleted.status_code == 204 and deleted.content == b""
    assert client.delete(path, headers=auth).status_code == 404
    assert db_connection.scalar(select(Tag.id).where(Tag.id == tag["tag_id"])) is None


def test_tag_sorting_and_other_user_isolation(
    client, auth, tag, account, db_connection
):
    """时间相同按 ID 升序；另一用户同名标签不会混入列表。"""
    second = client.post("/api/v2/tags", headers=auth, json={"name": "第二个"}).json()
    _, other = account()
    assert (
        client.post(
            "/api/v2/tags", headers=other, json={"name": tag["name"]}
        ).status_code
        == 201
    )
    ids = [tag["tag_id"], second["tag_id"]]
    db_connection.execute(
        update(Tag)
        .where(Tag.id.in_(ids))
        .values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
    )
    result = client.get("/api/v2/tags", headers=auth)
    assert result.status_code == 200
    assert [t["tag_id"] for t in result.json()] == sorted(ids)
    path = f"/api/v2/tags/{tag['tag_id']}"
    assert client.patch(path, headers=other, json={"name": "越权"}).status_code == 404
    assert client.delete(path, headers=other).status_code == 404


@pytest.mark.parametrize("name", ["", "  ", "x" * 51, None])
def test_tag_validation(client, auth, tag, name):
    """创建与改名都拒绝无效名称。"""
    assert (
        client.post("/api/v2/tags", headers=auth, json={"name": name}).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/v2/tags/{tag['tag_id']}", headers=auth, json={"name": name}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "identifier", ["not-a-uuid", "00000000-0000-0000-0000-000000000000"]
)
def test_missing_tag(client, auth, identifier):
    """格式异常与查无记录均按 404 处理。"""
    assert (
        client.patch(
            f"/api/v2/tags/{identifier}", headers=auth, json={"name": "标签"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v2/tags/{identifier}", headers=auth).status_code == 404


def test_delete_tag_cascades_links_only(client, auth, entry, tag, db_connection):
    """删除标签清理关联，但书架记录保留。"""
    path = f"/api/v2/entries/{entry['entry_id']}"
    assert client.put(f"{path}/tags/{tag['tag_id']}", headers=auth).status_code == 204
    assert (
        client.delete(f"/api/v2/tags/{tag['tag_id']}", headers=auth).status_code == 204
    )
    assert (
        db_connection.scalar(
            select(EntryTag.entry_id).where(EntryTag.entry_id == entry["entry_id"])
        )
        is None
    )
    assert client.get(path, headers=auth).json()["tags"] == []
