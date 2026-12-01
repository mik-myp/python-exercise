"""私有路由认证覆盖、未知查询参数拦截与浏览器 CORS 契约测试。"""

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
    """全部 12 条私有路由在未带令牌时都必须返回带 Bearer 头的 401。"""
    request_fn = getattr(client, method)
    if body is not None:
        response = request_fn(f"/api/v2{path}", json=body)
    else:
        response = request_fn(f"/api/v2{path}")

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
    """非列表接口通过 NoQuery 拒绝任何未声明的查询参数。"""
    request_fn = getattr(client, method)
    if body is not None:
        response = request_fn(
            f"/api/v2{path}?unexpected=1", headers=auth, json=body
        )
    else:
        response = request_fn(f"/api/v2{path}?unexpected=1", headers=auth)

    assert response.status_code == 422


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_cors_preflight_allows_frontend_and_bearer(client, origin):
    """CORS 预检允许本地前端两个源携带 JSON 与 Bearer 请求头发起 PATCH 等请求。"""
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
    """未配置的前端源或未批准的自定义请求头，在预检阶段即返回 400。"""
    # 1. 未在允许列表中的外部域名：返回 400 且不回写 Allow-Origin 头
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

    # 2. 合法前端源但申请未批准的请求头：同样返回 400
    bad_header = client.options(
        "/api/v2/entries",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-unapproved",
        },
    )
    assert bad_header.status_code == 400


@pytest.mark.parametrize(
    "path,expected_status",
    [
        ("/health", 200),
        ("/users/me", 401),
        ("/health?unknown=1", 422),
        ("/missing", 404),
    ],
)
def test_cors_present_on_success_and_errors(client, path, expected_status):
    """成功响应以及 401/404/422 错误响应都必须带 CORS 头，否则浏览器会吞掉业务错误。"""
    response = client.get(
        f"/api/v2{path}",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == expected_status
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
