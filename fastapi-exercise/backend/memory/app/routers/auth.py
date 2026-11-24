from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from app.config import Settings
from app.deps import get_current_user, get_settings, get_store
from app.errors import unauthorized_error
from app.schemas import AccessToken, LoginInput, NoQuery, UserCreate, UserPublic, UserStored
from app.security import (
    create_access_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.store import MemoryStore

router = APIRouter(prefix="/api/v1", tags=["auth"])


def _authenticate_user(store: MemoryStore, username: str, password: str) -> UserStored | None:
    stored_user = store.find_user_by_username(username)
    if stored_user is None:
        verify_dummy_password(password)
        return None
    if verify_password(password, stored_user.password_hash):
        return stored_user
    return None


@router.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_input: Annotated[UserCreate, Body()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> UserStored:
    """注册新用户；公开响应由 UserPublic 过滤掉 password_hash。"""
    if store.find_user_by_username(user_input.username) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )
    password_hash = hash_password(user_input.password)
    return store.create_user(user_input.username, password_hash)


@router.post(
    "/auth/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
)
def login(
    login_input: Annotated[LoginInput, Body()],
    _query: Annotated[NoQuery, Query()],
    store: Annotated[MemoryStore, Depends(get_store)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AccessToken:
    """校验用户名与密码并签发短期 Bearer JWT。"""
    stored_user = _authenticate_user(store, login_input.username, login_input.password)
    if stored_user is None:
        raise unauthorized_error("用户名或密码错误")

    token = create_access_token(stored_user.id, settings)
    return AccessToken(
        access_token=token,
        expires_in=settings.access_token_expire_seconds,
    )


@router.get(
    "/users/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
def get_me(
    current_user: Annotated[UserStored, Depends(get_current_user)],
    _query: Annotated[NoQuery, Query()],
) -> UserStored:
    """返回当前登录用户的公开资料。"""
    return current_user
