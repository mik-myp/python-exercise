"""认证、输入脱敏与用户状态的回归测试。"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import delete, select

from app.config import SECRET_KEY
from app.models import User
from app.security import decode_access_token, verify_password


def test_register_login_me_and_password_hash(client, db_connection):
    """注册只公开账号信息，密码保留原样并按哈希存储。"""
    username = f"reader_{uuid4().hex}"
    password = "  password with spaces  "
    response = client.post(
        "/api/v2/auth/register",
        json={"username": f" {username} ", "password": password},
    )
    assert response.status_code == 201
    user = response.json()
    assert set(user) == {"id", "username"}
    assert user["username"] == username
    stored_hash = db_connection.scalar(
        select(User.password_hash).where(User.id == user["id"])
    )
    assert stored_hash != password
    assert verify_password(password, stored_hash)
    assert not verify_password(password.strip(), stored_hash)

    login = client.post(
        "/api/v2/auth/login", json={"username": username, "password": password}
    )
    assert login.status_code == 200
    token = login.json()
    assert set(token) == {"access_token", "token_type", "expires_in"}
    assert token["token_type"] == "bearer" and token["expires_in"] == 1800
    assert decode_access_token(token["access_token"]) == user["id"]
    me = client.get(
        "/api/v2/users/me", headers={"Authorization": f"Bearer {token['access_token']}"}
    )
    assert me.status_code == 200 and me.json() == user


def test_duplicate_username_and_case_sensitivity(client, account):
    """去空白后重名返回 409，大小写不同仍可注册。"""
    user, _ = account()
    body = {"username": f" {user['username']} ", "password": "test-password"}
    assert client.post("/api/v2/auth/register", json=body).status_code == 409
    body["username"] = user["username"].upper()
    assert client.post("/api/v2/auth/register", json=body).status_code == 201


def test_registration_unique_race_rolls_back(client, account, monkeypatch):
    """模拟预检查后的唯一冲突，真实触发约束并验证后续请求仍成功。"""
    from app.routers import auth as auth_router

    user, headers = account()
    monkeypatch.setattr(auth_router, "find_user_by_username", lambda *_: None)
    response = client.post(
        "/api/v2/auth/register",
        json={"username": user["username"], "password": "test-password"},
    )
    assert response.status_code == 409
    assert client.get("/api/v2/users/me", headers=headers).status_code == 200


def test_login_failures_are_indistinguishable(client, account):
    """不存在的用户与错误密码保持相同的公开失败响应。"""
    user, _ = account()
    responses = [
        client.post(
            "/api/v2/auth/login", json={"username": name, "password": "wrong-password"}
        )
        for name in (user["username"], f"missing_{uuid4().hex}")
    ]
    for response in responses:
        assert response.status_code == 401
        assert response.json() == {"detail": "用户名或密码错误"}
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header", [None, "Basic abc", "Bearer", "Bearer nonsense"])
def test_invalid_authorization(client, header):
    """缺少凭证、错误方案和损坏令牌统一返回 Bearer 401。"""
    response = client.get(
        "/api/v2/users/me", headers={} if header is None else {"Authorization": header}
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "kind",
    [
        "expired",
        "wrong-key",
        "missing-exp",
        "missing-sub",
        "empty-sub",
        "numeric-sub",
        "deleted-user",
    ],
)
def test_token_claims_and_deleted_user(client, account, db_connection, kind):
    """验证签名、必要声明、时效和用户仍存在这四层边界。"""
    user, _ = account()
    claims = {"sub": user["id"], "exp": datetime.now(UTC) + timedelta(minutes=5)}
    key = SECRET_KEY
    if kind == "expired":
        claims["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    elif kind == "wrong-key":
        key = "different-test-only-signing-key-1234567890"
    elif kind == "missing-exp":
        claims.pop("exp")
    elif kind == "missing-sub":
        claims.pop("sub")
    elif kind == "empty-sub":
        claims["sub"] = ""
    elif kind == "numeric-sub":
        claims["sub"] = 123
    else:
        db_connection.execute(delete(User).where(User.id == user["id"]))
    token = jwt.encode(claims, key, algorithm="HS256")
    response = client.get(
        "/api/v2/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "body",
    [
        {"username": " ", "password": "p@ss!"},
        {"username": "x" * 51, "password": "test-password"},
        {"username": "reader", "password": "x" * 129},
        {"username": "reader", "password": "test-password", "user_id": "forged"},
    ],
)
@pytest.mark.parametrize("path", ["register", "login"])
def test_credentials_validation_never_echoes_inputs(client, body, path):
    """无效和额外输入返回 422，诊断中不含 input、ctx 或密码。"""
    response = client.post(f"/api/v2/auth/{path}", json=body)
    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "msg", "type"}
    assert body["password"] not in response.text
