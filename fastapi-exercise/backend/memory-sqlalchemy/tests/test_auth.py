"""认证闭环：注册、密码哈希、唯一冲突回滚、登录、JWT 校验与 422 脱敏测试。"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import delete, select

from app.config import SECRET_KEY
from app.models import User
from app.security import JWT_ALGORITHM, decode_access_token, verify_password


def test_register_login_and_me_flow(client, db_connection):
    """注册去用户名首尾空白、原样哈希密码，登录后可凭 Bearer Token 读取 /users/me。"""
    username = f"reader_{uuid4().hex}"
    password = "  password with spaces  "

    # 1. 注册：返回 id/username，不泄露密码哈希
    registered = client.post(
        "/api/v2/auth/register",
        json={"username": f" {username} ", "password": password},
    )
    assert registered.status_code == 201
    user = registered.json()
    assert set(user) == {"id", "username"}
    assert user["username"] == username

    # 2. 直查数据库核对密码已加盐哈希且保留原始空格
    stored_hash = db_connection.scalar(
        select(User.password_hash).where(User.id == user["id"])
    )
    assert stored_hash != password
    assert verify_password(password, stored_hash)
    assert not verify_password(password.strip(), stored_hash)

    # 3. 登录签发 1800 秒 Bearer JWT，sub 指向当前用户
    logged_in = client.post(
        "/api/v2/auth/login",
        json={"username": username, "password": password},
    )
    assert logged_in.status_code == 200
    token_body = logged_in.json()
    assert set(token_body) == {"access_token", "token_type", "expires_in"}
    assert token_body["token_type"] == "bearer"
    assert token_body["expires_in"] == 1800
    assert decode_access_token(token_body["access_token"]) == user["id"]

    # 4. 携带令牌读取当前用户资料
    me = client.get(
        "/api/v2/users/me",
        headers={"Authorization": f"Bearer {token_body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json() == user


def test_duplicate_username_and_case_sensitivity(client, account):
    """去空白后的同名注册返回 409，纯大小写不同视为不同用户名。"""
    user, _ = account()

    dup = client.post(
        "/api/v2/auth/register",
        json={"username": f" {user['username']} ", "password": "test-password"},
    )
    assert dup.status_code == 409

    upper = client.post(
        "/api/v2/auth/register",
        json={"username": user["username"].upper(), "password": "test-password"},
    )
    assert upper.status_code == 201


def test_register_unique_race_rolls_back(client, account, monkeypatch):
    """模拟并发绕过前置查重，直接撞库唯一约束 23505 时应回滚并转 409。"""
    from app.routers import auth as auth_router

    user, headers = account()
    monkeypatch.setattr(auth_router, "find_user_by_username", lambda *_: None)

    conflict = client.post(
        "/api/v2/auth/register",
        json={"username": user["username"], "password": "test-password"},
    )
    assert conflict.status_code == 409
    assert client.get("/api/v2/users/me", headers=headers).status_code == 200


@pytest.mark.parametrize(
    ("username_override", "password"),
    [
        ("nonexistent_user", "test-password"),
        (None, "wrong-password-123"),
    ],
)
def test_login_failures_return_unified_401(client, account, username_override, password):
    """用户不存在与密码错误均返回相同的 401 文案与 Bearer 挑战头。"""
    user, _ = account()
    username = username_override or user["username"]

    response = client.post(
        "/api/v2/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "用户名或密码错误"}


def test_invalid_jwt_variants_rejected(client, account, db_connection):
    """缺头、非 Bearer、篡改、错密钥、过期、缺 sub/exp 及用户已删的令牌均返 401。"""
    user, valid_headers = account()
    now = datetime.now(UTC)
    future = now + timedelta(minutes=10)
    past = now - timedelta(minutes=10)

    bad_headers = [
        {},
        {"Authorization": "Basic abcdef"},
        {"Authorization": "Bearer not-a-jwt"},
        {
            "Authorization": "Bearer "
            + jwt.encode(
                {"sub": user["id"], "exp": future},
                "wrong-secret-key-at-least-32-bytes-long",
                algorithm=JWT_ALGORITHM,
            )
        },
        {
            "Authorization": "Bearer "
            + jwt.encode({"sub": user["id"], "exp": past}, SECRET_KEY, algorithm=JWT_ALGORITHM)
        },
        {
            "Authorization": "Bearer "
            + jwt.encode({"sub": user["id"]}, SECRET_KEY, algorithm=JWT_ALGORITHM)
        },
        {
            "Authorization": "Bearer "
            + jwt.encode({"exp": future}, SECRET_KEY, algorithm=JWT_ALGORITHM)
        },
        {
            "Authorization": "Bearer "
            + jwt.encode({"sub": "", "exp": future}, SECRET_KEY, algorithm=JWT_ALGORITHM)
        },
    ]

    for headers in bad_headers:
        resp = client.get("/api/v2/users/me", headers=headers)
        assert resp.status_code == 401
        assert resp.headers["www-authenticate"] == "Bearer"

    # 删除用户后，原有效令牌再查库也应返回 401
    db_connection.execute(delete(User).where(User.id == user["id"]))
    assert client.get("/api/v2/users/me", headers=valid_headers).status_code == 401


def test_validation_error_does_not_echo_password(client):
    """422 校验错误响应应剥离 input 字段，不回显用户提交的明文密码。"""
    secret_input = "short1"
    response = client.post(
        "/api/v2/auth/register",
        json={"username": "valid_name", "password": secret_input},
    )

    assert response.status_code == 422
    assert secret_input not in response.text
    for item in response.json()["detail"]:
        assert set(item) == {"loc", "msg", "type"}
