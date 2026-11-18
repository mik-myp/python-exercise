from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Depends, status

app = FastAPI()


def get_bearer_token(authorization: Annotated[str | None, Header()] = None) -> str:
    print("1：进入依赖", flush=True)

    http_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="需要认证",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not authorization:
        raise http_exception

    scheme, separator, remainder = authorization.partition(" ")

    token = remainder.lstrip(" ")

    if scheme.lower() != "bearer" or separator != " " or not token:
        raise http_exception

    print("2：依赖正常返回", flush=True)

    return token


@app.get("/demo/token-info")
def read_bearer_token(token: Annotated[str, Depends(get_bearer_token)]):
    print("3：执行路由", flush=True)
    return {"token_length": len(token)}
