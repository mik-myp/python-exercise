"""共享依赖：把 Authorization header 转成当前用户 UserPublic。"""

from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.models import UserPublic
from app.security import decode_access_token
from app.storage import MemoryStore, get_memory_store

# tokenUrl 是 OpenAPI 文档中的实际登录路径：/login。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

StoreDep = Annotated[MemoryStore, Depends(get_memory_store)]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    store: StoreDep,
) -> UserPublic:
    """依赖的类型流：Bearer str -> JWT payload dict -> UserStored -> UserPublic。"""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录凭证无效或已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload: dict[str, Any] = decode_access_token(token)
        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise unauthorized
    except jwt.InvalidTokenError as error:
        raise unauthorized from error

    stored_user = store.users.get(subject)
    if stored_user is None:
        raise unauthorized

    return UserPublic(id=stored_user.id, username=stored_user.username)


CurrentUser = Annotated[UserPublic, Depends(get_current_user)]
