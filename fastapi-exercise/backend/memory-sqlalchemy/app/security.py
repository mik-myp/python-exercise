import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User

# 读取项目根目录的 .env，并强制校验 JWT 签名密钥已配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY 不存在")

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_SECONDS = 1800

hasher = PasswordHash.recommended()  # 默认使用 Argon2id 单向加盐哈希


# 用户不存在时用这份假哈希空跑一次校验，缩小和真实密码校验的耗时差
DUMMY_PASSWORD_HASH = hasher.hash("dummy_password")


def hash_password(password: str) -> str:
    """将明文密码转为带随机盐的哈希字符串。"""
    return hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """校验明文密码是否与已存哈希匹配。"""
    return hasher.verify(password, password_hash)


def verify_dummy_password(password: str) -> bool:
    """对不存在的用户执行一次假哈希校验，避免响应过快暴露账号状态。"""
    return hasher.verify(password, DUMMY_PASSWORD_HASH)


def create_access_token(user_id: str) -> str:
    """为指定用户 ID 签发带过期时间的 HS256 JWT。"""
    # 1. 计算令牌过期时间（UTC）
    expires_at = datetime.now(UTC) + timedelta(seconds=ACCESS_TOKEN_SECONDS)

    # 2. 写入主体 sub 与过期时间 exp，并用服务端密钥签名
    claims = {"sub": user_id, "exp": expires_at}

    return jwt.encode(claims, SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> str:
    """验签并校验过期时间，成功时返回令牌里的用户 ID。"""
    # 1. 验签、校验 exp，并要求 sub 和 exp 同时存在
    token_claims = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={
            "require": ["sub", "exp"],
        },
    )

    # 2. 防御校验：确保 sub 是非空字符串
    sub = token_claims["sub"]

    if not isinstance(sub, str) or not sub:
        raise jwt.InvalidTokenError("invalid sub claim")

    return sub


def unauthorized_error(detail: str = "认证凭证无效"):
    """抛出带 Bearer 挑战头的统一 401 异常。"""
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def find_user_by_username(db: Session, username: str) -> User | None:
    """按精确用户名查找用户，不存在时返回 None。"""
    return db.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()


def authenticate_user(db: Session, username: str, password: str) -> User:
    """校验登录用户名与密码，失败时统一抛出 401。"""
    # 1. 先按用户名查库
    db_user = find_user_by_username(db, username)

    # 2. 用户不存在时跑一次假哈希，再返回统一 401
    if not db_user:
        verify_dummy_password(password)
        unauthorized_error("用户名或密码错误")

    # 3. 用户存在时校验密码哈希，确保失败路径严格只跑一次哈希
    if verify_password(password, db_user.password_hash):
        return db_user

    unauthorized_error("用户名或密码错误")
