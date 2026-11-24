from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.config import Settings

_password_hasher = PasswordHash.recommended()

# 用户不存在时执行同算法假哈希校验，避免通过响应耗时差异枚举用户名。
_DUMMY_PASSWORD_HASH = _password_hasher.hash("dummy-password")


def hash_password(plain_password: str) -> str:
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _password_hasher.verify(plain_password, password_hash)


def verify_dummy_password(plain_password: str) -> None:
    _password_hasher.verify(plain_password, _DUMMY_PASSWORD_HASH)


def create_access_token(user_id: str, settings: Settings) -> str:
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.access_token_expire_seconds)
    claims = {"sub": user_id, "exp": expires_at}
    return jwt.encode(claims, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str, settings: Settings) -> str:
    """验签、校验 exp/sub 并返回用户 ID；失败抛出 jwt.InvalidTokenError。"""
    claims = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp"]},
    )
    sub = claims["sub"]
    if not isinstance(sub, str) or not sub:
        raise jwt.InvalidTokenError("invalid sub claim")
    return sub
