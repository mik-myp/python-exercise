import os
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

import jwt
from fastapi import (
    Body,
    Depends,
    FastAPI,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
    status,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import MISSING, BaseModel, ConfigDict, Field, StringConstraints

password_hasher = PasswordHash.recommended()  # 创建项目采用的密码哈希工具。

SECRET_KEY = os.getenv("SECRET_KEY")  # 用于签发和验证访问令牌的密钥。

# 用户不存在时用此哈希执行一次密码验证，避免该路径跳过验证。
DUMMY_PASSWORD_HASH = password_hasher.hash("dummy-password")

BEARER_SCHEME = HTTPBearer()  # 从请求头提取 Bearer 凭证的安全方案。
CORS_ALLOWED_ORIGINS = ["http://localhost:5173"]  # 允许访问接口的前端来源。

if not SECRET_KEY:
    raise RuntimeError("缺少 SECRET_KEY 环境变量")


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """返回校验错误，但不回显被拒绝的输入值。"""
    sanitized_errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse({"detail": sanitized_errors}, status_code=422)


class NoQuery(BaseModel):
    """拒绝接口未声明的查询参数。"""

    model_config = ConfigDict(extra="forbid")


class UserCreate(BaseModel):
    """校验注册请求中的用户名和密码。"""

    model_config = ConfigDict(extra="forbid")
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=50,
        ),
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserPublic(BaseModel):
    """用户接口允许返回的字段。"""

    id: str
    username: str


class UserStore(BaseModel):
    """内存中的用户记录，包含密码哈希。"""

    id: str
    username: str
    password_hash: str


class LoginInput(BaseModel):
    """校验登录请求中的用户名和密码。"""

    model_config = ConfigDict(extra="forbid")
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=50,
        ),
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class AccessToken(BaseModel):
    """登录接口返回的令牌字段。"""

    access_token: str
    token_type: str
    expires_in: int


class EntryCreate(BaseModel):
    """校验新增书架记录的请求字段。"""

    model_config = ConfigDict(extra="forbid")

    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=200,
        ),
    ]
    author: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    ]
    status: Literal["want", "reading", "finished"] = "want"


class EntryStored(BaseModel):
    """内存中的书架记录，包含所属用户 ID。"""

    entry_id: str
    user_id: str
    title: str
    author: str
    status: Literal["want", "reading", "finished"]


class BookPublic(BaseModel):
    """响应中的书名和作者。"""

    title: str
    author: str


class EntryPublic(BaseModel):
    """书架接口返回的记录结构。"""

    entry_id: str
    book: BookPublic
    status: Literal["want", "reading", "finished"]


class EntryUpdate(BaseModel):
    """校验部分更新请求。"""

    model_config = ConfigDict(extra="forbid")

    title: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True,
                min_length=1,
                max_length=200,
            ),
        ]
        | MISSING
    ) = MISSING
    author: (
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
        ]
        | MISSING
    ) = MISSING
    status: Literal["want", "reading", "finished"] | MISSING = MISSING


users: dict[str, UserStore] = {}  # 以用户 ID 为键保存用户记录。

# 按 entries[用户 ID][书架记录 ID] 保存各用户的书架。
entries: dict[str, dict[str, EntryStored]] = {}


def find_user_by_username(username: str) -> UserStore | None:
    """按用户名查找已存储的用户。"""
    for stored_user in users.values():
        if stored_user.username == username:
            return stored_user
    return None


def authenticate_user(username: str, password: str) -> UserStore | None:
    """验证用户名和密码，成功时返回用户记录。"""
    # 1. 先按用户名查找用户记录。
    stored_user = find_user_by_username(username)

    # 2. 用户不存在时验证假哈希，使其也执行一次密码验证。
    if stored_user is None:
        password_hasher.verify(password, DUMMY_PASSWORD_HASH)
        return None

    # 3. 用户存在时验证其保存的密码哈希。
    if password_hasher.verify(password, stored_user.password_hash):
        return stored_user
    return None


def create_access_token(user_id: str) -> str:
    """为用户 ID 签发带签名的访问令牌。"""
    # 1. 将令牌有效期设为当前时间起的 30 分钟。
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=30)

    # 2. 以用户 ID 作为 sub，并使用 HS256 签名。
    token_claims = {"sub": user_id, "exp": expires_at}
    return jwt.encode(token_claims, SECRET_KEY, algorithm="HS256")


def get_verified_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(BEARER_SCHEME)],
) -> str:
    """验证 Bearer 令牌并返回其中的用户 ID。"""
    # 1. 验证签名与过期时间，并要求令牌包含 sub 和 exp。
    try:
        token_claims = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=["HS256"],
            options={
                "require": ["sub", "exp"],
            },
        )
    except jwt.InvalidTokenError:
        # 2. 所有令牌校验错误都转换为带 Bearer 挑战的 401。
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证凭证失败",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # 3. 只把已验证的用户 ID 交给后续用户查找依赖。
    return token_claims["sub"]


def get_current_user(
    user_id: Annotated[str, Depends(get_verified_user_id)],
) -> UserStore:
    """根据已验证令牌中的用户 ID 查找当前用户。"""
    # 1. 令牌有效性已由上一个依赖检查；这里确认用户记录仍存在。
    current_user = users.get(user_id)

    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证凭证无效",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return current_user


@app.get("/api/v1/health")
def check_health(query: Annotated[NoQuery, Query()]) -> dict[str, str]:
    """返回 API 的健康状态和版本。"""
    print("进入 health 路由")
    return {"status": "ok", "version": "v1"}


@app.post(
    "/api/v1/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_input: Annotated[UserCreate, Body()],
    query: Annotated[NoQuery, Query()],
) -> UserStore:
    """注册用户；响应模型会排除密码哈希。"""
    print("进入 register 路由")

    # 1. 检查用户名是否已被使用，重复时返回 409。
    existing_user = find_user_by_username(user_input.username)
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    # 2. 生成用户 ID，并哈希密码后再保存。
    user_id = str(uuid4())
    password_hash = password_hasher.hash(user_input.password)

    # 3. 创建并保存用户记录。
    stored_user = UserStore(
        id=user_id, username=user_input.username, password_hash=password_hash
    )

    users[user_id] = stored_user

    # 4. 返回记录，公开字段由响应模型筛选。
    return stored_user


@app.post(
    "/api/v1/auth/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
)
def login(
    login_input: Annotated[LoginInput, Body()],
    query: Annotated[NoQuery, Query()],
) -> AccessToken:
    """验证登录凭据并签发访问令牌。"""
    # 1. 验证凭据；失败时统一返回 401。
    stored_user = authenticate_user(login_input.username, login_input.password)
    if stored_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或者密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # 2. 为验证通过的用户签发令牌。
    access_token = create_access_token(stored_user.id)

    # 3. 返回令牌及其类型和有效期。
    return AccessToken(
        access_token=access_token,
        token_type="bearer",
        expires_in=1800,
    )


@app.get(
    "/api/v1/users/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
def get_current_user_profile(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    query: Annotated[NoQuery, Query()],
) -> UserStore:
    """返回当前登录用户的公开资料。"""
    return current_user


def to_public_entry(entry: EntryStored) -> EntryPublic:
    """将内部书架记录转换为公开响应模型。"""
    return EntryPublic(
        entry_id=entry.entry_id,
        book=BookPublic(title=entry.title, author=entry.author),
        status=entry.status,
    )


@app.post(
    "/api/v1/entries",
    response_model=EntryPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_entry(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    entry_input: Annotated[EntryCreate, Body()],
    query: Annotated[NoQuery, Query()],
) -> EntryPublic:
    """向当前用户的书架添加书目。"""
    # 1. 首次添加时初始化当前用户的书架。
    if current_user.id not in entries:
        entries[current_user.id] = {}

    user_entries = entries[current_user.id]

    # 2. 同一用户不能重复添加相同书名和作者的书。
    for existing_entry in user_entries.values():
        if (
            existing_entry.title == entry_input.title
            and existing_entry.author == entry_input.author
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该书已在书架中",
            )

    # 3. 为通过检查的书目创建记录。
    entry_id = str(uuid4())
    stored_entry = EntryStored(
        entry_id=entry_id,
        user_id=current_user.id,
        title=entry_input.title,
        author=entry_input.author,
        status=entry_input.status,
    )

    # 4. 保存记录并构造响应。
    user_entries[entry_id] = stored_entry

    return to_public_entry(stored_entry)


@app.get(
    "/api/v1/entries", response_model=list[EntryPublic], status_code=status.HTTP_200_OK
)
def list_entries(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    query: Annotated[NoQuery, Query()],
) -> list[EntryPublic]:
    """按记录 ID 升序返回当前用户的书架。"""
    user_entries = entries.get(current_user.id, {})
    ordered_entries = sorted(user_entries.values(), key=lambda entry: entry.entry_id)
    return [to_public_entry(entry) for entry in ordered_entries]


@app.get(
    "/api/v1/entries/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def get_entry(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    query: Annotated[NoQuery, Query()],
) -> EntryPublic:
    """返回当前用户的一条书架记录。"""
    user_entries = entries.get(current_user.id, {})
    entry = user_entries.get(entry_id)

    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    return to_public_entry(entry)


@app.patch(
    "/api/v1/entries/{entry_id}",
    response_model=EntryPublic,
    status_code=status.HTTP_200_OK,
)
def update_entry(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    entry_updates: Annotated[EntryUpdate, Body()],
    query: Annotated[NoQuery, Query()],
) -> EntryPublic:
    """部分更新当前用户的一条书架记录。"""
    # 1. 只在当前用户的书架中查找记录。
    user_entries = entries.get(current_user.id, {})
    existing_entry = user_entries.get(entry_id)

    # 2. 找不到记录时返回 404。
    if existing_entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    # 3. 合并请求中提交的字段，生成候选记录。
    submitted_updates = entry_updates.model_dump(exclude_unset=True)
    updated_entry = existing_entry.model_copy(update=submitted_updates)

    # 4. 查重时排除当前记录。
    for other_entry in user_entries.values():
        if other_entry.entry_id == entry_id:
            continue

        if (
            other_entry.title == updated_entry.title
            and other_entry.author == updated_entry.author
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="书名或作者重复",
            )

    # 5. 查重通过后写回并返回记录。
    user_entries[entry_id] = updated_entry

    return to_public_entry(updated_entry)


@app.delete("/api/v1/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(
    current_user: Annotated[UserStore, Depends(get_current_user)],
    entry_id: Annotated[str, Path()],
    query: Annotated[NoQuery, Query()],
) -> Response:
    """删除当前用户的一条书架记录。"""
    user_entries = entries.get(current_user.id, {})
    existing_entry = user_entries.get(entry_id)

    if existing_entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书架记录不存在",
        )

    del user_entries[entry_id]

    return Response(status_code=status.HTTP_204_NO_CONTENT)
