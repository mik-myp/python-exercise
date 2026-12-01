"""认证覆盖、严格输入与浏览器跨域契约。"""

import pytest


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("get", "/users/me", None),
        ("get", "/tags", None),
        ("post", "/tags", {"name": "标签"}),
        ("patch", "/tags/missing", {"name": "标签"}),
        ("delete", "/tags/missing", None),
        ("get", "/entries", None),
        ("post", "/entries", {"title": "书", "author": "人"}),
        ("get", "/entries/missing", None),
        ("patch", "/entries/missing", {}),
        ("delete", "/entries/missing", None),
        ("put", "/entries/missing/tags/missing", None),
        ("delete", "/entries/missing/tags/missing", None),
    ],
)
def test_every_private_route_requires_auth(client, method, path, body):
    """所有私有接口均由认证依赖保护。"""
    response = getattr(client, method)(
        f"/api/v2{path}", **({"json": body} if body is not None else {})
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("get", "/health", None),
        ("post", "/auth/register", {"username": "reader", "password": "test-password"}),
        ("post", "/auth/login", {"username": "reader", "password": "test-password"}),
        ("get", "/users/me", None),
        ("get", "/tags", None),
        ("post", "/tags", {"name": "标签"}),
        ("post", "/entries", {"title": "书", "author": "人"}),
    ],
)
def test_unknown_query_is_rejected(client, auth, method, path, body):
    """非列表接口也拒绝未声明的查询参数。"""
    response = getattr(client, method)(
        f"/api/v2{path}?unexpected=1",
        headers=auth,
        **({"json": body} if body is not None else {}),
    )
    assert response.status_code == 422


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_cors_preflight_allows_frontend_and_bearer(client, origin):
    """允许本地前端用 JSON 与 Bearer 发起跨域请求。"""
    response = client.options(
        "/api/v2/entries",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "PATCH" in response.headers["access-control-allow-methods"]


def test_cors_denies_unknown_origin_and_headers(client):
    """拒绝未配置来源及未批准请求头的预检。"""
    for origin, headers in (
        ("https://untrusted.example", "authorization"),
        ("http://localhost:5173", "x-unapproved"),
    ):
        response = client.options(
            "/api/v2/entries",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": headers,
            },
        )
        assert response.status_code == 400
        if origin.startswith("https"):
            assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/health", 200),
        ("/users/me", 401),
        ("/health?unknown=1", 422),
        ("/missing", 404),
    ],
)
def test_cors_present_on_success_and_errors(client, path, expected):
    """业务失败也须让浏览器读取真实状态，避免统一误报网络故障。"""
    response = client.get(f"/api/v2{path}", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == expected
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
