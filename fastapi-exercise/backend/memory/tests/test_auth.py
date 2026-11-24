from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, load_settings
from app.store import MemoryStore


def test_load_settings_requires_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        load_settings()

    monkeypatch.setenv("SECRET_KEY", "")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        load_settings()


def test_health_ok_and_rejects_unknown_query(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "version": "v1"}

    bad = client.get("/api/v1/health?debug=1")
    assert bad.status_code == 422
    assert bad.json()["detail"][0]["loc"] == ["query", "debug"]
    assert "input" not in bad.json()["detail"][0]


def test_register_trims_username_hides_password_and_rejects_duplicate(
    client: TestClient,
) -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={"username": "  alice  ", "password": "secret1234"},
    )
    assert res.status_code == 201
    data = res.json()
    assert set(data.keys()) == {"id", "username"}
    assert data["username"] == "alice"

    dup = client.post(
        "/api/v1/auth/register",
        json={"username": "alice", "password": "another-password"},
    )
    assert dup.status_code == 409

    extra = client.post(
        "/api/v1/auth/register",
        json={"id": "fake", "username": "bob", "password": "secret1234"},
    )
    assert extra.status_code == 422
    assert extra.json()["detail"][0]["loc"] == ["body", "id"]


def test_validation_error_does_not_echo_sensitive_input(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={"username": "bob", "password": "123"},
    )
    assert res.status_code == 422
    assert "123" not in res.text
    for item in res.json()["detail"]:
        assert set(item.keys()) == {"loc", "msg", "type"}


def test_login_and_me_success_and_failures(
    client: TestClient,
    settings: Settings,
    store: MemoryStore,
) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"username": "alice", "password": "  pass1234  "},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    # 密码保留两端空白，不自动 strip
    wrong_trim = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "pass1234"},
    )
    assert wrong_trim.status_code == 401
    assert wrong_trim.headers["www-authenticate"] == "Bearer"

    # 不存在用户（即便输入恰好等于假哈希明文）仍返回统一 401
    ghost = client.post(
        "/api/v1/auth/login",
        json={"username": "nobody", "password": "dummy-password"},
    )
    assert ghost.status_code == 401
    assert ghost.headers["www-authenticate"] == "Bearer"

    # 正确登录并校验签发令牌与 /users/me
    ok = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "  pass1234  "},
    )
    assert ok.status_code == 200
    token_body = ok.json()
    assert token_body["token_type"] == "bearer"
    assert token_body["expires_in"] == settings.access_token_expire_seconds

    claims = jwt.decode(
        token_body["access_token"],
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp"]},
    )
    assert claims["sub"] == user_id

    me = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json() == {"id": user_id, "username": "alice"}

    # 过期令牌、错误密钥与被清空的用户均返回 401 + Bearer 挑战头
    expired = jwt.encode(
        {"sub": user_id, "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    for bad_header in (
        {},
        {"Authorization": "Basic abc"},
        {"Authorization": f"Bearer {expired}"},
        {"Authorization": "Bearer not-a-jwt"},
    ):
        r = client.get("/api/v1/users/me", headers=bad_header)
        assert r.status_code == 401
        assert r.headers["www-authenticate"] == "Bearer"

    # 模拟进程重启清空内存后，原有效签名令牌仍应被拒绝
    store.clear()
    after_restart = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_body['access_token']}"},
    )
    assert after_restart.status_code == 401
    assert after_restart.headers["www-authenticate"] == "Bearer"


def test_cors_allows_localhost_and_loopback(client: TestClient) -> None:
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        res = client.options(
            "/api/v1/auth/register",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert res.status_code == 200
        assert res.headers["access-control-allow-origin"] == origin

    denied = client.options(
        "/api/v1/auth/register",
        headers={
            "Origin": "http://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert denied.status_code == 400
