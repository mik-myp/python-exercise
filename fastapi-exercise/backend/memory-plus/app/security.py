"""密码哈希与 JWT：这里只做字符串转换和校验，不访问内存仓库。"""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

# 每次应用导入时生成一次；进程重启后旧 token 全部失效。
SECRET_KEY = secrets.token_hex(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()
# 用户不存在时也执行一次校验，减少通过响应时间猜测用户名是否存在的信号。
DUMMY_HASH = password_hash.hash("memory-plus-dummy-password")


def get_password_hash(plain_password: str) -> str:
    """明文密码 str -> Argon2 哈希 str；函数不保存任何状态。"""

    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """明文密码 str + 哈希 str -> bool。"""

    return password_hash.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    """用户 ID str -> JWT payload dict -> 签名后的 token str。"""

    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES,
    )
    payload: dict[str, Any] = {"sub": subject, "exp": expires_at}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """token str -> 校验后的 payload dict；校验失败抛出 jwt.InvalidTokenError。"""

    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "exp"]},
    )
