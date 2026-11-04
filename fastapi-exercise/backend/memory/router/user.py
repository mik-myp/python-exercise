import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

import jwt
from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from model.user import Token, UserCreate, UserPublic, UserStored
from pwdlib import PasswordHash

router = APIRouter(prefix="/user", tags=["user"])

users_dict: dict[str, UserStored] = {}


"""登录相关接口"""
SECRET_KEY = secrets.token_hex(32)
ALGORITHM = "HS256"  # 加密方式
ACCESS_TOKEN_EXPIRE_MINUTES = 30  # token 过期时长


password_hash = PasswordHash.recommended()

DUMMY_HASH = password_hash.hash("dummypassword")

oauth2_schema = OAuth2PasswordBearer(tokenUrl="login")


def verify_password(plain_password, hashed_password):
    """校验密码"""
    return password_hash.verify(plain_password, hashed_password)


def get_password_hash(password):
    """对密码进行 hash 加密"""
    return password_hash.hash(password)


def create_access_token(data: dict):
    """创建 access token"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = data.copy()
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(oauth2_schema)]):
    """根据 token 获取验证签名，获取用户信息"""
    credentials_exception = HTTPException(
        status_code=401,
        detail="登录凭证无效或已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user_sub_id = payload.get("sub")
        if not user_sub_id:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception
    user = users_dict.get(user_sub_id)
    if not user:
        raise credentials_exception
    return UserPublic(id=user.id, username=user.username)


async def exist_user(username: str):
    """判断是否存在相同的用户"""
    result = find_user_by_username(username)
    if result:
        raise HTTPException(status_code=409, detail="用户名已存在")


def find_user_by_username(username: str):
    """按唯一用户名查找用户；内存字典本身以用户 UUID 为键。"""
    return next(
        (user for user in users_dict.values() if user.username == username),
        None,
    )


@router.post("/register", response_model=UserPublic, status_code=201)
async def register(user: Annotated[UserCreate, Body()]):
    """用户注册"""
    await exist_user(user.username)
    hashed_password = get_password_hash(user.password)
    user_id = str(uuid4())
    user_store = UserStored(
        id=user_id, username=user.username, hashed_password=hashed_password
    )
    users_dict[user_id] = user_store
    return UserPublic(id=user_id, username=user.username)


@router.post("/login")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """用户登录"""
    user_store = find_user_by_username(form_data.username.strip())
    if (not user_store) or (
        not verify_password(form_data.password, user_store.hashed_password)
    ):
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token({"sub": user_store.id})
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me")
async def get_me(current_user: Annotated[UserPublic, Depends(get_current_user)]):
    """获取用户自身信息"""
    return current_user
