"""个人标签 CRUD、确定性排序、冲突回滚、归属隔离与级联删除测试。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, update

from app.models import EntryTag, Tag


def test_tag_lifecycle_and_conflict_rollback(client, auth, tag, db_connection):
    """覆盖标签创建、同名幂等、重名冲突回滚、重命名与删除全流程。"""
    tag_path = f"/api/v2/tags/{tag['tag_id']}"
    assert set(tag) == {"tag_id", "name", "created_at"}

    # 1. 改回原名称属于幂等操作，直接返回 200 与原记录
    same_name = client.patch(tag_path, headers=auth, json={"name": tag["name"]})
    assert same_name.status_code == 200
    assert same_name.json() == tag

    # 2. 创建去空白后的同名标签返回 409
    duplicate = client.post(
        "/api/v2/tags", headers=auth, json={"name": f" {tag['name']} "}
    )
    assert duplicate.status_code == 409

    # 3. 改名撞上本人已有标签返回 409，并能正常回滚继续改名为新名称
    second = client.post("/api/v2/tags", headers=auth, json={"name": "另一个"}).json()
    conflict = client.patch(tag_path, headers=auth, json={"name": second["name"]})
    assert conflict.status_code == 409

    renamed = client.patch(tag_path, headers=auth, json={"name": " 改名后 "})
    assert renamed.status_code == 200
    assert renamed.json() == {**tag, "name": "改名后"}

    # 4. 删除返回 204 空响应，再删返回 404，数据库中确实已清除
    deleted = client.delete(tag_path, headers=auth)
    assert deleted.status_code == 204
    assert deleted.content == b""

    assert client.delete(tag_path, headers=auth).status_code == 404
    assert db_connection.scalar(select(Tag.id).where(Tag.id == tag["tag_id"])) is None


def test_tag_sorting_and_other_user_isolation(
    client, auth, tag, account, db_connection
):
    """标签时间相同时固定按 ID 升序；不同用户可建同名标签且互不可见。"""
    second = client.post("/api/v2/tags", headers=auth, json={"name": "第二个"}).json()
    _, other_auth = account()

    # 1. 另一用户创建同名标签应成功（唯一约束按 user_id + name 隔离）
    other_created = client.post(
        "/api/v2/tags", headers=other_auth, json={"name": tag["name"]}
    )
    assert other_created.status_code == 201

    # 2. 把两个标签的 created_at 改到同一时刻，验证列表严格按 tag_id 升序且不混入他人标签
    tag_ids = [tag["tag_id"], second["tag_id"]]
    db_connection.execute(
        update(Tag)
        .where(Tag.id.in_(tag_ids))
        .values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
    )

    listed = client.get("/api/v2/tags", headers=auth)
    assert listed.status_code == 200
    assert [item["tag_id"] for item in listed.json()] == sorted(tag_ids)

    # 3. 另一用户尝试修改或删除本人标签时，统一返回 404（不泄露存在性）
    tag_path = f"/api/v2/tags/{tag['tag_id']}"
    assert client.patch(tag_path, headers=other_auth, json={"name": "越权"}).status_code == 404
    assert client.delete(tag_path, headers=other_auth).status_code == 404


@pytest.mark.parametrize("name", ["", "  ", "x" * 51, None])
def test_tag_validation(client, auth, tag, name):
    """创建与重命名接口都应拒绝空串、纯空白、超长和 null 名称。"""
    create_resp = client.post("/api/v2/tags", headers=auth, json={"name": name})
    update_resp = client.patch(
        f"/api/v2/tags/{tag['tag_id']}", headers=auth, json={"name": name}
    )

    assert create_resp.status_code == 422
    assert update_resp.status_code == 422


@pytest.mark.parametrize(
    "identifier", ["not-a-uuid", "00000000-0000-0000-0000-000000000000"]
)
def test_missing_tag(client, auth, identifier):
    """非法格式 ID 与不存在的 UUID 均按 404 处理。"""
    patch_resp = client.patch(
        f"/api/v2/tags/{identifier}", headers=auth, json={"name": "标签"}
    )
    delete_resp = client.delete(f"/api/v2/tags/{identifier}", headers=auth)

    assert patch_resp.status_code == 404
    assert delete_resp.status_code == 404


def test_delete_tag_cascades_links_only(client, auth, entry, tag, db_connection):
    """删除标签会级联清除 entry_tags 关联，但保留书架记录本身。"""
    entry_path = f"/api/v2/entries/{entry['entry_id']}"

    # 1. 先给书架记录贴上标签，再删除这个标签
    attach_resp = client.put(f"{entry_path}/tags/{tag['tag_id']}", headers=auth)
    assert attach_resp.status_code == 204

    delete_resp = client.delete(f"/api/v2/tags/{tag['tag_id']}", headers=auth)
    assert delete_resp.status_code == 204

    # 2. 关联行已被外键级联删除，书架详情仍可查且 tags 变为空列表
    remaining_link = db_connection.scalar(
        select(EntryTag.entry_id).where(EntryTag.entry_id == entry["entry_id"])
    )
    assert remaining_link is None
    assert client.get(entry_path, headers=auth).json()["tags"] == []
