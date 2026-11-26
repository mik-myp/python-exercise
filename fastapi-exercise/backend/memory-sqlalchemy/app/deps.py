from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import User
from app.security import decode_access_token, unauthorized_error

# 提取 Bearer 请求头；关闭 auto_error，缺失时交由我们统一返回 401
BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """为每个 HTTP 请求提供独立数据库 Session，请求结束后自动关闭归池。"""
    with SessionLocal() as db:
        yield db


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER_SCHEME)],
    db: Annotated[Session, Depends(get_db)],
):
    """解析 Bearer 令牌并查库，返回当前登录用户。"""
    # 1. 缺少 Authorization 请求头或不是 Bearer 方案，直接 401
    if not credentials:
        unauthorized_error()

    # 2. 验签并取出 sub 中的用户 ID；伪造、篡改或过期统一转 401
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        unauthorized_error()

    # 3. 按主键查库确认用户仍存在，不存在同样返回 401
    current_user = db.get(User, user_id)

    if not current_user:
        unauthorized_error()

    return current_user
