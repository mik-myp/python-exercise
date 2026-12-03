"""个人标签 CRUD、同名幂等、冲突回滚、确定性排序与级联删除测试。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import EntryTag, Tag


def test_tag_crud_idempotent_and_conflict_rollback(client, auth, tag, db_connection):
    """覆盖标签创建、改同名幂等、重名冲突回滚、重命名与删除流程。"""
    tag_path = f"/api/v2/tags/{tag['tag_id']}"
    assert set(tag) == {"tag_id", "name", "created_at"}

    # 1. 改为原名直接幂等返回 200
    same = client.patch(tag_path, headers=auth, json={"name": tag["name"]})
    assert same.status_code == 200
    assert same.json() == tag

    # 2. 创建去空白后的同名标签返回 409
    dup = client.post("/api/v2/tags", headers=auth, json={"name": f" {tag['name']} "})
    assert dup.status_code == 409

    # 3. 重命名撞上本人已有标签返回 409，回滚后仍可正常改名
    second = client.post("/api/v2/tags", headers=auth, json={"name": "另一个"}).json()
    assert client.patch(tag_path, headers=auth, json={"name": second["name"]}).status_code == 409

    renamed = client.patch(tag_path, headers=auth, json={"name": " 新名字 "})
    assert renamed.status_code == 200
    assert renamed.json() == {**tag, "name": "新名字"}

    # 4. 删除返回 204 空响应，再删返回 404，数据库记录已清除
    deleted = client.delete(tag_path, headers=auth)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.delete(tag_path, headers=auth).status_code == 404
    assert db_connection.scalar(select(Tag.id).where(Tag.id == tag["tag_id"])) is None


def test_tag_deterministic_sort_and_user_isolation(client, auth, tag, account, db_connection):
    """同时间戳标签固定按 id 升序；不同用户可同名且互不可见、不可修改。"""
    second = client.post("/api/v2/tags", headers=auth, json={"name": "第二个"}).json()
    _, other_auth = account()

    # 1. 另一用户可创建同名标签
    assert client.post("/api/v2/tags", headers=other_auth, json={"name": tag["name"]}).status_code == 201

    # 2. 同时间戳下列表严格按 id 升序，不混入他人标签
    ids = [tag["tag_id"], second["tag_id"]]
    db_connection.execute(
        update(Tag).where(Tag.id.in_(ids)).values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
    )
    listed = client.get("/api/v2/tags", headers=auth)
    assert listed.status_code == 200
    assert [item["tag_id"] for item in listed.json()] == sorted(ids)

    # 3. 他人修改或删除本人标签统一返回 404
    tag_path = f"/api/v2/tags/{tag['tag_id']}"
    assert client.patch(tag_path, headers=other_auth, json={"name": "越权"}).status_code == 404
    assert client.delete(tag_path, headers=other_auth).status_code == 404


def test_delete_tag_cascades_entry_tags_only(client, auth, entry, tag, db_connection):
    """删除标签仅级联清理 entry_tags 关联行，保留书架记录本身。"""
    assert client.put(
        f"/api/v2/entries/{entry['entry_id']}/tags/{tag['tag_id']}", headers=auth
    ).status_code == 204

    assert client.delete(f"/api/v2/tags/{tag['tag_id']}", headers=auth).status_code == 204
    assert db_connection.scalar(
        select(EntryTag.tag_id).where(EntryTag.tag_id == tag["tag_id"])
    ) is None

    detail = client.get(f"/api/v2/entries/{entry['entry_id']}", headers=auth)
    assert detail.status_code == 200
    assert detail.json()["tags"] == []


@pytest.mark.parametrize("name", ["", "  ", "x" * 51, None])
def test_tag_validation_rejects_invalid_name(client, auth, tag, name):
    """空串、纯空白、超长和 null 标签名均返回 422。"""
    assert client.post("/api/v2/tags", headers=auth, json={"name": name}).status_code == 422
    assert client.patch(
        f"/api/v2/tags/{tag['tag_id']}", headers=auth, json={"name": name}
    ).status_code == 422
