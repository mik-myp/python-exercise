"""书架分页、组合筛选、字面搜索与查询次数。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import event, update

from app.models import BookshelfEntry


@pytest.fixture
def shelf(client, auth, tag):
    """建立覆盖大小写、通配符与多状态的书架样本。"""
    items = []
    for title, author, status in [
        ("Python 100%", "Alice", "reading"),
        ("python guide", "Bob", "want"),
        ("SQL_under/score", "Alice", "finished"),
        ("Python advanced", "Carol", "reading"),
    ]:
        response = client.post(
            "/api/v2/entries",
            headers=auth,
            json={"title": title, "author": author, "status": status},
        )
        assert response.status_code == 201
        items.append(response.json())
    for item in (items[0], items[2]):
        assert (
            client.put(
                f"/api/v2/entries/{item['entry_id']}/tags/{tag['tag_id']}", headers=auth
            ).status_code
            == 204
        )
    return items


def test_paging_deterministic_order_and_total(client, auth, shelf, db_connection):
    """同一时间仍稳定按 ID 排序，越界页保留过滤后的 total。"""
    ids = sorted(item["entry_id"] for item in shelf)
    db_connection.execute(
        update(BookshelfEntry)
        .where(BookshelfEntry.id.in_(ids))
        .values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
    )
    for sort in ("created_at_asc", "created_at_desc"):
        response = client.get(
            "/api/v2/entries",
            headers=auth,
            params={"sort": sort, "offset": 1, "limit": 2},
        )
        assert response.status_code == 200
        page = response.json()
        assert set(page) == {"items", "total", "offset", "limit"}
        assert [e["entry_id"] for e in page["items"]] == ids[1:3]
        assert (page["total"], page["offset"], page["limit"]) == (4, 1, 2)
    beyond = client.get("/api/v2/entries", headers=auth, params={"offset": 100}).json()
    assert beyond == {"items": [], "total": 4, "offset": 100, "limit": 20}


def test_sort_direction(client, auth, shelf, db_connection):
    """升降序确实以创建时间为第一排序键。"""
    for day, item in enumerate(shelf, start=1):
        db_connection.execute(
            update(BookshelfEntry)
            .where(BookshelfEntry.id == item["entry_id"])
            .values(created_at=datetime(2026, 1, day, tzinfo=UTC))
        )
    for sort, expected in (
        ("created_at_asc", shelf),
        ("created_at_desc", list(reversed(shelf))),
    ):
        page = client.get("/api/v2/entries", headers=auth, params={"sort": sort}).json()
        assert [e["entry_id"] for e in page["items"]] == [
            e["entry_id"] for e in expected
        ]


@pytest.mark.parametrize(
    "q,titles",
    [
        ("Python", {"Python 100%", "Python advanced"}),
        (" python ", {"python guide"}),
        ("Alice", {"Python 100%", "SQL_under/score"}),
        ("%", {"Python 100%"}),
        ("_", {"SQL_under/score"}),
        ("/", {"SQL_under/score"}),
        ("no-match", set()),
    ],
)
def test_literal_case_sensitive_search(client, auth, shelf, q, titles):
    """搜索包含作者，% 与 _ 等字符不应被当作 SQL 通配符。"""
    result = client.get("/api/v2/entries", headers=auth, params={"q": q}).json()
    assert result["total"] == len(titles)
    assert {item["book"]["title"] for item in result["items"]} == titles


def test_combined_filters_and_ownership(client, auth, shelf, tag, account):
    """状态、搜索、标签以 AND 组合，total 与关联标签保持归属隔离。"""
    params = {"status": "reading", "q": "Python", "tag_id": tag["tag_id"], "limit": 1}
    page = client.get("/api/v2/entries", headers=auth, params=params).json()
    assert page["total"] == 1 and page["items"][0]["entry_id"] == shelf[0]["entry_id"]
    assert page["items"][0]["tags"] == [tag]
    _, other = account()
    empty = client.get("/api/v2/entries", headers=other).json()
    assert empty["items"] == [] and empty["total"] == 0
    for headers, tag_id in ((other, tag["tag_id"]), (auth, "bad-id")):
        assert (
            client.get(
                "/api/v2/entries", headers=headers, params={"tag_id": tag_id}
            ).status_code
            == 404
        )


def test_tag_loading_has_constant_query_count(client, auth, shelf, db_connection):
    """一条与多条记录都只批量查一次标签，防止 N+1 回归。"""
    statements = []

    def record(_conn, _cursor, statement, _parameters, _context, _many):
        """只统计 SELECT，不把事务控制语句算作业务查询。"""
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(db_connection, "before_cursor_execute", record)
    try:
        counts = []
        for limit in (1, 100):
            statements.clear()
            response = client.get(
                "/api/v2/entries", headers=auth, params={"limit": limit}
            )
            assert response.status_code == 200
            assert len(response.json()["items"]) == min(limit, 4)
            counts.append(len(statements))
        assert counts == [4, 4]  # 当前用户、total、本页书目、批量标签。
    finally:
        event.remove(db_connection, "before_cursor_execute", record)


@pytest.mark.parametrize(
    "query",
    [
        {"offset": -1},
        {"offset": "x"},
        {"limit": 0},
        {"limit": 101},
        {"q": "  "},
        {"q": "x" * 101},
        {"status": "bad"},
        {"sort": "bad"},
        {"unknown": "x"},
    ],
)
def test_list_query_validation(client, auth, query):
    """分页、筛选与未知参数均遵循 422 契约。"""
    response = client.get("/api/v2/entries", headers=auth, params=query)
    assert response.status_code == 422
    assert all(
        set(error) == {"loc", "msg", "type"} for error in response.json()["detail"]
    )
