import os
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

app = FastAPI()


security = HTTPBearer()

signing_key = os.getenv("SECRET_KEY")


if not signing_key:
    raise RuntimeError("缺少 SECRET_KEY 环境变量")
else:
    print("「已读取签名密钥配置」：", signing_key)


def get_verified_subject(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> str:
    print("1：执行中间依赖", flush=True)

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


@app.get("/demo/subject")
def get_token_info(subject: Annotated[str, Depends(get_verified_subject)]):
    print("3. 执行路由", flush=True)
    return {"sub": subject}
