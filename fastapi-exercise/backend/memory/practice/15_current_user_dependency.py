import os
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

app = FastAPI()


security = HTTPBearer()

signing_key = os.getenv("SECRET_KEY")

users = {
    "user-1": {"id": "user-1", "username": "reader"},
}

if not signing_key:
    raise RuntimeError("缺少 SECRET_KEY 环境变量")
else:
    print("「已读取签名密钥配置」：", signing_key)


def get_verified_subject(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> str:
    print("1：执行第一个依赖", flush=True)

    try:
        verified_claims = jwt.decode(
            auth.credentials,
            signing_key,
            algorithms=["HS256"],
            options={
                "require": ["sub", "exp"],
            },
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证凭证无效",
            headers={"WWW-Authenticate": "Bearer"},
        )

    print("2：JWT 验证成功", flush=True)

    return verified_claims["sub"]


def get_current_user(
    user_id: Annotated[str, Depends(get_verified_subject)],
) -> dict[str, str]:
    print("3：执行第二个依赖", flush=True)

    user = users.get(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证凭证无效",
            headers={"WWW-Authenticate": "Bearer"},
        )

    print("4：用户读取成功", flush=True)

    return user


@app.get("/demo/users/me")
def get_me(user: Annotated[dict[str, str], Depends(get_current_user)]):
    print("5. 执行路由", flush=True)
    return {"id": user["id"], "username": user["username"]}
