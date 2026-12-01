"""认证闭环、密码哈希、令牌校验与 422 脱敏的回归测试。"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import delete, select

from app.config import SECRET_KEY
from app.models import User
from app.security import decode_access_token, verify_password


def test_register_login_me_and_password_hash(client, db_connection):
    """注册仅公开账号信息、密码保留首尾空格并哈希落库，登录后可读取 /users/me。"""
    username = f"reader_{uuid4().hex}"
    password = "  password with spaces  "

    # 1. 注册：用户名应自动去首尾空白，密码原文不能被裁剪或明文落库
    registered = client.post(
        "/api/v2/auth/register",
        json={"username": f" {username} ", "password": password},
    )
    assert registered.status_code == 201

    user = registered.json()
    assert set(user) == {"id", "username"}
    assert user["username"] == username

    # 2. 查库核对密码哈希：不等于明文，且只匹配保留空格的原密码
    stored_hash = db_connection.scalar(
        select(User.password_hash).where(User.id == user["id"])
    )
    assert stored_hash != password
    assert verify_password(password, stored_hash)
    assert not verify_password(password.strip(), stored_hash)

    # 3. 登录签发短期 Bearer JWT，并验证令牌内 sub 指向当前用户
    logged_in = client.post(
        "/api/v2/auth/login",
        json={"username": username, "password": password},
    )
    assert logged_in.status_code == 200

    token_data = logged_in.json()
    assert set(token_data) == {"access_token", "token_type", "expires_in"}
    assert token_data["token_type"] == "bearer"
    assert token_data["expires_in"] == 1800
    assert decode_access_token(token_data["access_token"]) == user["id"]

    # 4. 携带 Bearer 令牌访问 /users/me，返回与注册一致的公开用户信息
    me = client.get(
        "/api/v2/users/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json() == user


def test_duplicate_username_and_case_sensitivity(client, account):
    """用户名去空白后重名返回 409，大小写不同视为不同账号。"""
    user, _ = account()

    # 1. 带首尾空格的同名注册应被判定为重名冲突
    duplicate = client.post(
        "/api/v2/auth/register",
        json={"username": f" {user['username']} ", "password": "test-password"},
    )
    assert duplicate.status_code == 409

    # 2. 纯大小写不同仍可正常注册（collation="C" 区分大小写）
    uppercase_register = client.post(
        "/api/v2/auth/register",
        json={"username": user["username"].upper(), "password": "test-password"},
    )
    assert uppercase_register.status_code == 201


def test_registration_unique_race_rolls_back(client, account, monkeypatch):
    """模拟并发竞态绕过预检查，直接撞上数据库唯一约束后应回滚并转 409。"""
    from app.routers import auth as auth_router

    user, headers = account()

    # 1. 临时让前置查重返回 None，强行进入 db.commit() 触发 23505 唯一冲突分支
    monkeypatch.setattr(auth_router, "find_user_by_username", lambda *_: None)

    response = client.post(
        "/api/v2/auth/register",
        json={"username": user["username"], "password": "test-password"},
    )
    assert response.status_code == 409

    # 2. 验证失败后已正确 rollback，后续请求仍可正常使用数据库
    assert client.get("/api/v2/users/me", headers=headers).status_code == 200


def test_login_failures_are_indistinguishable(client, account):
    """用户不存在与密码错误必须返回完全一致的 401 响应与 Bearer 挑战头。"""
    user, _ = account()

    for username in (user["username"], f"missing_{uuid4().hex}"):
        response = client.post(
            "/api/v2/auth/login",
            json={"username": username, "password": "wrong-password"},
        )
        assert response.status_code == 401
        assert response.json() == {"detail": "用户名或密码错误"}
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header", [None, "Basic abc", "Bearer", "Bearer nonsense"])
def test_invalid_authorization(client, header):
    """缺少凭证、认证方案错误或损坏令牌，统一返回带 Bearer 头的 401。"""
    headers = {} if header is None else {"Authorization": header}
    response = client.get("/api/v2/users/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "case",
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
def test_token_claims_and_deleted_user(client, account, db_connection, case):
    """覆盖签名错误、过期、缺声明、sub 类型非法与用户已被删除 4 类令牌失效场景。"""
    user, _ = account()
    claims = {"sub": user["id"], "exp": datetime.now(UTC) + timedelta(minutes=5)}
    signing_key = SECRET_KEY

    # 1. 按当前测试场景构造非法载荷或删除对应用户
    if case == "expired":
        claims["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    elif case == "wrong-key":
        signing_key = "different-test-only-signing-key-1234567890"
    elif case == "missing-exp":
        claims.pop("exp")
    elif case == "missing-sub":
        claims.pop("sub")
    elif case == "empty-sub":
        claims["sub"] = ""
    elif case == "numeric-sub":
        claims["sub"] = 123
    else:
        db_connection.execute(delete(User).where(User.id == user["id"]))

    # 2. 携带伪造/失效令牌请求受保护接口，必须统一返回 401
    token = jwt.encode(claims, signing_key, algorithm="HS256")
    response = client.get(
        "/api/v2/users/me",
        headers={"Authorization": f"Bearer {token}"},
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
    """认证接口校验失败返回脱敏后的 422，只保留 loc/msg/type，绝不回显密码原文。"""
    response = client.post(f"/api/v2/auth/{path}", json=body)

    assert response.status_code == 422
    for error in response.json()["detail"]:
        assert set(error) == {"loc", "msg", "type"}
    assert body["password"] not in response.text
