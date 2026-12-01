"""书架列表分页、确定性排序、组合筛选、字面搜索与防 N+1 查询回归测试。"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import event, update

from app.models import BookshelfEntry


@pytest.fixture
def shelf(client, auth, tag):
    """创建 4 条覆盖大小写、通配符与多状态的样本书架记录，并给其中 2 条贴上标签。"""
    samples = [
        ("Python 100%", "Alice", "reading"),
        ("python guide", "Bob", "want"),
        ("SQL_under/score", "Alice", "finished"),
        ("Python advanced", "Carol", "reading"),
    ]

    # 1. 依次添加 4 本样本书
    items = []
    for title, author, reading_status in samples:
        response = client.post(
            "/api/v2/entries",
            headers=auth,
            json={"title": title, "author": author, "status": reading_status},
        )
        assert response.status_code == 201
        items.append(response.json())

    # 2. 给第 1 条和第 3 条贴上测试标签，供筛选和批量查标签验证
    for item in (items[0], items[2]):
        link_resp = client.put(
            f"/api/v2/entries/{item['entry_id']}/tags/{tag['tag_id']}",
            headers=auth,
        )
        assert link_resp.status_code == 204

    return items


def test_paging_deterministic_order_and_total(client, auth, shelf, db_connection):
    """时间相同时无论升降序都固定按 entry_id 升序；越界页仍返回过滤后的真实 total。"""
    sorted_ids = sorted(item["entry_id"] for item in shelf)

    # 1. 把 4 条记录的 created_at 统一改成同一时刻，测试第二排序键
    db_connection.execute(
        update(BookshelfEntry)
        .where(BookshelfEntry.id.in_(sorted_ids))
        .values(created_at=datetime(2026, 1, 1, tzinfo=UTC))
    )

    # 2. 两种排序方向下取 offset=1, limit=2，第二排序键均为 entry_id 升序
    for sort_order in ("created_at_asc", "created_at_desc"):
        response = client.get(
            "/api/v2/entries",
            headers=auth,
            params={"sort": sort_order, "offset": 1, "limit": 2},
        )
        assert response.status_code == 200

        page = response.json()
        assert set(page) == {"items", "total", "offset", "limit"}
        assert [item["entry_id"] for item in page["items"]] == sorted_ids[1:3]
        assert page["total"] == 4
        assert page["offset"] == 1
        assert page["limit"] == 2

    # 3. offset 越界时 items 为空，但 total 仍反映真实总数
    beyond = client.get("/api/v2/entries", headers=auth, params={"offset": 100}).json()
    assert beyond == {"items": [], "total": 4, "offset": 100, "limit": 20}


def test_sort_direction(client, auth, shelf, db_connection):
    """创建时间不同时，created_at_asc 与 created_at_desc 严格按时间正反序排列。"""
    # 1. 给 4 条记录依次赋 1 月 1 日～4 日的递增创建时间
    for day, item in enumerate(shelf, start=1):
        db_connection.execute(
            update(BookshelfEntry)
            .where(BookshelfEntry.id == item["entry_id"])
            .values(created_at=datetime(2026, 1, day, tzinfo=UTC))
        )

    # 2. 核对升序与降序返回顺序
    expected_orders = [
        ("created_at_asc", shelf),
        ("created_at_desc", list(reversed(shelf))),
    ]
    for sort_order, expected_items in expected_orders:
        page = client.get(
            "/api/v2/entries", headers=auth, params={"sort": sort_order}
        ).json()
        assert [item["entry_id"] for item in page["items"]] == [
            item["entry_id"] for item in expected_items
        ]


@pytest.mark.parametrize(
    "keyword,expected_titles",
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
def test_literal_case_sensitive_search(client, auth, shelf, keyword, expected_titles):
    """搜索同时匹配书名与作者，严格区分大小写，且把 %、_、/ 当作普通字面字符。"""
    result = client.get("/api/v2/entries", headers=auth, params={"q": keyword}).json()

    assert result["total"] == len(expected_titles)
    assert {item["book"]["title"] for item in result["items"]} == expected_titles


def test_combined_filters_and_ownership(client, auth, shelf, tag, account):
    """status、q、tag_id 按 AND 组合过滤，并严格执行跨用户归属隔离。"""
    # 1. 同时按 status + q + tag_id 过滤，应精准命中第一条记录并附带关联标签
    page = client.get(
        "/api/v2/entries",
        headers=auth,
        params={
            "status": "reading",
            "q": "Python",
            "tag_id": tag["tag_id"],
            "limit": 1,
        },
    ).json()
    assert page["total"] == 1
    assert page["items"][0]["entry_id"] == shelf[0]["entry_id"]
    assert page["items"][0]["tags"] == [tag]

    # 2. 另一用户的书架为空，看不到任何他人记录
    _, other_auth = account()
    empty = client.get("/api/v2/entries", headers=other_auth).json()
    assert empty["items"] == []
    assert empty["total"] == 0

    # 3. 传他人标签或不存在的 tag_id 均返回 404（不静默返回空列表）
    for headers, tag_id in ((other_auth, tag["tag_id"]), (auth, "bad-id")):
        response = client.get(
            "/api/v2/entries", headers=headers, params={"tag_id": tag_id}
        )
        assert response.status_code == 404


def test_tag_loading_has_constant_query_count(client, auth, shelf, db_connection):
    """无论本页返回 1 条还是多条记录，SELECT 次数都恒定为 4 条（防止 N+1 回归）。"""
    select_statements: list[str] = []

    def record_select(_conn, _cursor, statement, _parameters, _context, _many):
        """只统计 SELECT 语句，排除 SAVEPOINT 等事务控制指令。"""
        if statement.lstrip().upper().startswith("SELECT"):
            select_statements.append(statement)

    # 1. 在当前测试连接上挂载 SQLAlchemy 执行前监听器
    event.listen(db_connection, "before_cursor_execute", record_select)
    try:
        # 2. 分别以 limit=1（返回 1 条）和 limit=100（返回 4 条）请求列表
        query_counts: list[int] = []
        for limit in (1, 100):
            select_statements.clear()
            response = client.get(
                "/api/v2/entries", headers=auth, params={"limit": limit}
            )
            assert response.status_code == 200
            assert len(response.json()["items"]) == min(limit, 4)
            query_counts.append(len(select_statements))

        # 3. 两次均只发 4 条 SELECT：当前用户、COUNT(total)、本页书目、批量 IN 查标签
        assert query_counts == [4, 4]
    finally:
        event.remove(db_connection, "before_cursor_execute", record_select)


@pytest.mark.parametrize(
    "invalid_query",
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
def test_list_query_validation(client, auth, invalid_query):
    """非法分页、空白/超长搜索词、非法枚举和未知参数均返回脱敏 422。"""
    response = client.get("/api/v2/entries", headers=auth, params=invalid_query)

    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "msg", "type"}
