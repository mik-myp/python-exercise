"""书架列表分页、联合筛选、字面搜索、确定性排序与防 N+1 查询测试。"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, update

from app.models import BookshelfEntry


@pytest.fixture
def shelf(client, auth, db_connection):
    """创建 4 条带不同状态、标签与特殊字符的书架记录，供列表用例复用。"""
    t_tech = client.post("/api/v2/tags", headers=auth, json={"name": "技术"}).json()
    t_fav = client.post("/api/v2/tags", headers=auth, json={"name": "精选"}).json()

    specs = [
        ("Python 100%", "Alice", "finished", [t_tech, t_fav]),
        ("SQL_under/score", "Alice", "reading", [t_tech]),
        ("python guide", "Bob", "reading", [t_fav]),
        ("普通书目", "Charlie", "want", []),
    ]
    created = []
    for title, author, status_val, tags in specs:
        item = client.post(
            "/api/v2/entries",
            headers=auth,
            json={"title": title, "author": author, "status": status_val},
        ).json()
        for t in tags:
            assert client.put(
                f"/api/v2/entries/{item['entry_id']}/tags/{t['tag_id']}", headers=auth
            ).status_code == 204
        created.append(item)

    # 固定创建时间：第 2、3 条同时间，用来验证按 id 升序的次排序
    base = datetime(2026, 11, 1, 10, 0, 0, tzinfo=UTC)
    for item, seconds in zip(created, (0, 10, 10, 20)):
        db_connection.execute(
            update(BookshelfEntry)
            .where(BookshelfEntry.id == item["entry_id"])
            .values(created_at=base + timedelta(seconds=seconds))
        )

    return {"entries": created, "tech": t_tech, "fav": t_fav}


def test_listing_sort_pagination_and_combined_filters(client, auth, shelf, account):
    """验证默认倒序、次排序、分页 total 与 status + tag_id + q 联合筛选。"""
    entries = shelf["entries"]
    mid_pair = sorted([entries[1]["entry_id"], entries[2]["entry_id"]])

    # 1. 默认倒序 + 同时间按 id 升序
    default_list = client.get("/api/v2/entries", headers=auth).json()
    assert default_list["total"] == 4
    assert [x["entry_id"] for x in default_list["items"]] == [
        entries[3]["entry_id"],
        mid_pair[0],
        mid_pair[1],
        entries[0]["entry_id"],
    ]

    # 2. 分页与越界 offset：total 始终反映过滤后总条数
    paged = client.get("/api/v2/entries?offset=1&limit=2", headers=auth).json()
    assert paged["total"] == 4
    assert [x["entry_id"] for x in paged["items"]] == mid_pair

    beyond = client.get("/api/v2/entries?offset=10&limit=5", headers=auth).json()
    assert beyond["total"] == 4 and beyond["items"] == []

    # 3. 联合筛选（status + tag_id + q）
    filtered = client.get(
        "/api/v2/entries",
        headers=auth,
        params={"status": "reading", "tag_id": shelf["tech"]["tag_id"], "q": "Alice"},
    ).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["entry_id"] == entries[1]["entry_id"]

    # 4. 筛选他人标签或不存在标签返回 404
    _, other_auth = account()
    other_tag = client.post("/api/v2/tags", headers=other_auth, json={"name": "他人"}).json()
    assert client.get(f"/api/v2/entries?tag_id={other_tag['tag_id']}", headers=auth).status_code == 404
    assert client.get("/api/v2/entries?tag_id=00000000-0000-0000-0000-000000000000", headers=auth).status_code == 404


@pytest.mark.parametrize(
    ("keyword", "expected_titles"),
    [
        ("Python", {"Python 100%"}),
        ("python", {"python guide"}),
        ("Alice", {"Python 100%", "SQL_under/score"}),
        ("%", {"Python 100%"}),
        ("_", {"SQL_under/score"}),
        ("/", {"SQL_under/score"}),
        ("不存在的词", set()),
    ],
)
def test_literal_case_sensitive_search(client, auth, shelf, keyword, expected_titles):
    """搜索匹配书名与作者，区分大小写，且将 %、_、/ 视作普通字面字符。"""
    resp = client.get("/api/v2/entries", headers=auth, params={"q": keyword}).json()
    assert {item["book"]["title"] for item in resp["items"]} == expected_titles
    assert resp["total"] == len(expected_titles)


def test_listing_avoids_n_plus_1_queries(client, auth, shelf, db_connection):
    """无论本页返回 1 条还是 4 条记录，列表接口执行的 SQL 条数保持恒定（无 N+1）。"""

    def count_queries(limit: int) -> int:
        """监听底层 SQL 执行次数，返回单次列表请求的查询总数。"""
        count = 0

        def on_execute(*_args):
            nonlocal count
            count += 1

        event.listen(db_connection, "before_cursor_execute", on_execute)
        try:
            resp = client.get(f"/api/v2/entries?limit={limit}", headers=auth)
            assert resp.status_code == 200
            return count
        finally:
            event.remove(db_connection, "before_cursor_execute", on_execute)

    # 1 条和 4 条的 SQL 次数应完全相同（查用户 + 算 total + 查本页 + 批量 IN 查标签）
    assert count_queries(1) == count_queries(4)
