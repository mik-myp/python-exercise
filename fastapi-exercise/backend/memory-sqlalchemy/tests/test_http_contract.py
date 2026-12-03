"""私有路由认证守卫、NoQuery 参数拦截与 CORS 跨域预检契约测试。"""

import pytest


@pytest.mark.parametrize(
    ("method", "path", "body"),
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
    """未携带 Bearer Token 访问私有接口时，统一返回带 WWW-Authenticate 头的 401。"""
    response = client.request(method.upper(), f"/api/v2{path}", json=body)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("method", "path", "body"),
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
def test_non_list_routes_reject_unknown_query(client, auth, method, path, body):
    """非列表接口使用 NoQuery 拒绝一切未声明查询参数。"""
    response = client.request(
        method.upper(), f"/api/v2{path}?unexpected=1", headers=auth, json=body
    )
    assert response.status_code == 422


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_cors_preflight_allows_local_frontend(client, origin):
    """允许白名单里的本地前端源携带 Authorization 和 Content-Type 发起预检。"""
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


def test_cors_blocks_unknown_origin_and_headers(client):
    """未在白名单中的源或未批准的自定义请求头在预检阶段被拦截。"""
    bad_origin = client.options(
        "/api/v2/entries",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert bad_origin.status_code == 400
    assert "access-control-allow-origin" not in bad_origin.headers

    bad_header = client.options(
        "/api/v2/entries",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-custom-secret",
        },
    )
    assert bad_header.status_code == 400
