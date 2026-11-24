from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings
from app.errors import unauthorized_error
from app.schemas import UserStored
from app.security import decode_access_token
from app.store import MemoryStore

bearer_scheme = HTTPBearer()


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_store(request: Request) -> MemoryStore:
    return request.app.state.store


def get_verified_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> str:
    try:
        return decode_access_token(credentials.credentials, settings)
    except jwt.InvalidTokenError:
        raise unauthorized_error("认证凭证无效")


def get_current_user(
    user_id: Annotated[str, Depends(get_verified_user_id)],
    store: Annotated[MemoryStore, Depends(get_store)],
) -> UserStored:
    user = store.get_user(user_id)
    if user is None:
        raise unauthorized_error("认证凭证无效")
    return user
