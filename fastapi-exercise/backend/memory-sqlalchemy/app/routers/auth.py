from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import User
from app.schemas import AccessToken, LoginInput, NoQuery, UserCreate, UserPublic
from app.security import (
    ACCESS_TOKEN_SECONDS,
    authenticate_user,
    create_access_token,
    find_user_by_username,
    hash_password,
)

router = APIRouter(prefix="/api/v2", tags=["auth"])


@router.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    query: Annotated[NoQuery, Query()],
    data: Annotated[UserCreate, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """注册新用户；公开响应由 UserPublic 自动过滤密码哈希。"""
    # 1. 先查一次用户名，普通重复直接返回 409，省去白跑一次耗时的 Argon2 密码哈希
    existing_user = find_user_by_username(db, data.username)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    # 2. 对明文密码做单向加盐哈希，再构造用户对象（数据库绝不存明文密码）
    password_hash = hash_password(data.password)

    user = User(username=data.username, password_hash=password_hash)

    # 3. 写入数据库，兜底处理“并发同时注册同名账号”的竞态窗口：
    #    两个请求可能同时通过第 1 步查重，但数据库唯一约束只会放过 1 个，另一个会抛 IntegrityError（PostgreSQL 唯一冲突码 23505）
    #    注意：发生 IntegrityError 后当前 Session 事务已进入失败状态，必须先 db.rollback() 再继续或报错
    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="用户名已存在",
            )
        else:
            # 不是唯一冲突的其他数据库异常，裸 raise 原样抛出，不吞错
            raise

    # 4. 直接返回 ORM 实例，由 response_model=UserPublic 自动读取属性并过滤掉 password_hash
    return user


@router.post(
    "/auth/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
)
def login(
    query: Annotated[NoQuery, Query()],
    data: Annotated[LoginInput, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """校验用户名与密码，通过后签发短期 Bearer JWT。"""
    # 1. 验证凭据，失败时内部统一抛出 401
    existing_user = authenticate_user(db, data.username, data.password)

    # 2. 用用户 ID 签发访问令牌并按契约结构返回
    token = create_access_token(existing_user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_SECONDS,
    }


@router.get(
    "/users/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
def get_current_user_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    query: Annotated[NoQuery, Query()],
):
    """返回当前登录用户的公开资料。"""
    # 认证和查库已由 get_current_user 依赖完成，这里直接交由响应模型过滤输出
    return current_user
