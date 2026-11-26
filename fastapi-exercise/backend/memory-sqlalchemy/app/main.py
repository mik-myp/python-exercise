from typing import Annotated

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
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

app = FastAPI(title="Memory v2")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """返回校验错误，但不回显被拒绝的输入值。"""
    # 只保留位置、原因与类型，剥离 input 防止把密码原文写进 422 响应
    sanitized_errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse({"detail": sanitized_errors}, status_code=422)


@app.get("/api/v2/health")
def check_health(
    query: Annotated[NoQuery, Query()],
):
    """健康检查：确认应用可正常响应，不耦合数据库查询。"""
    return {"status": "ok", "version": "v2"}


@app.post(
    "/api/v2/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    query: Annotated[NoQuery, Query()],
    data: Annotated[UserCreate, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """注册新用户；公开响应由 UserPublic 自动过滤密码哈希。"""
    # 1. 先查一次用户名，普通重复直接返回 409，省去白跑 Argon2 哈希
    existing_user = find_user_by_username(db, data.username)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    # 2. 对明文密码做单向加盐哈希，再构造用户对象
    password_hash = hash_password(data.password)

    user = User(username=data.username, password_hash=password_hash)

    # 3. 写入数据库；并发撞上唯一约束（23505）时先回滚再转 409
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
            raise

    # 4. 返回 ORM 实例，交由 UserPublic 按属性序列化
    return user


@app.post(
    "/api/v2/auth/login",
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


@app.get(
    "/api/v2/users/me",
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
