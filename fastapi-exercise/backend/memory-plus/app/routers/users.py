"""注册、登录和当前用户接口。"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.dependencies import CurrentUser, StoreDep
from app.models import Token, UserCreate, UserPublic, UserStored
from app.security import (
    DUMMY_HASH,
    create_access_token,
    get_password_hash,
    verify_password,
)
from app.storage import MemoryStore

router = APIRouter(tags=["认证与用户"])


def find_user_by_username(store: MemoryStore, username: str) -> UserStored | None:
    """用户名 str -> 内部用户 UserStored | None。

    users 字典按用户 ID 建键，所以这里按用户名线性查找。
    数据量变大后，才需要考虑额外索引或数据库查询。
    """

    return next(
        (user for user in store.users.values() if user.username == username),
        None,
    )


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="注册用户",
)
async def register(
    payload: Annotated[UserCreate, Body()],
    store: StoreDep,
) -> UserPublic:
    """JSON -> UserCreate -> UserStored -> UserPublic。"""

    if find_user_by_username(store, payload.username) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    user_id = str(uuid4())
    stored_user = UserStored(
        id=user_id,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
    )
    store.users[user_id] = stored_user

    return UserPublic(id=stored_user.id, username=stored_user.username)


@router.post(
    "/login",
    response_model=Token,
    summary="登录并获取访问令牌",
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    store: StoreDep,
) -> Token:
    """表单 str + str -> 校验密码 -> 用户 ID str -> Token。"""

    username = form_data.username.strip()
    stored_user = find_user_by_username(store, username)

    if stored_user is None:
        verify_password(form_data.password, DUMMY_HASH)
        password_is_valid = False
    else:
        password_is_valid = verify_password(
            form_data.password,
            stored_user.hashed_password,
        )

    if not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(stored_user.id)
    return Token(access_token=access_token, token_type="bearer")


@router.get(
    "/user/me",
    response_model=UserPublic,
    summary="获取当前用户",
)
async def read_current_user(current_user: CurrentUser) -> UserPublic:
    """依赖已经完成 JWT 校验，路由只做输出。"""

    return current_user
