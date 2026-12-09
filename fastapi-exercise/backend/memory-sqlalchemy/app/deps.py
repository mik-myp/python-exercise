from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import User
from app.security import decode_access_token, unauthorized_error

# 提取请求头 Authorization: Bearer <token>：
# - 必须设 auto_error=False，因为默认 True 在缺请求头时会直接返回 403 且不带 WWW-Authenticate 头
# - 关掉后由我们自己在下方统一抛出标准的 401 + WWW-Authenticate: Bearer
BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """为每个 HTTP 请求提供独立数据库 Session，请求结束后自动关闭归池。"""
    # 用 yield 生成器托管生命周期：
    # 1. 请求进来时打开 with SessionLocal() 并把 db 交（yield）给路由函数使用
    # 2. 路由函数执行完毕（无论正常返回还是抛异常）后，回到 with 末尾自动关闭连接归还连接池
    # 注意：StreamingResponse 路由下要等推流彻底结束才会退出这里，所以流式接口前段查完库必须手动 db.close()
    with SessionLocal() as db:
        yield db


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER_SCHEME)],
    db: Annotated[Session, Depends(get_db)],
):
    """解析 Bearer 令牌并查库，返回当前登录用户。"""
    # 1. 缺少 Authorization 请求头或前缀不是 Bearer，直接统一返 401
    if not credentials:
        unauthorized_error()

    # 2. 用服务端密钥验签并检查过期时间 exp，取出载荷里的用户 ID（sub）
    #    只要令牌伪造、被篡改、签名不对或已过期，pyjwt 都会抛 InvalidTokenError，统一转 401
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        unauthorized_error()

    # 3. 令牌验签通过不代表账号一定还在（例如用户已被注销删除），按主键回查一次数据库兜底
    current_user = db.get(User, user_id)

    if not current_user:
        unauthorized_error()

    return current_user
