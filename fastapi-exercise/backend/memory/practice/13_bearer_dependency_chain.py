from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

app = FastAPI()

security = HTTPBearer()


def get_bearer_token(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> str:
    print("1：执行中间依赖", flush=True)
    return auth.credentials


@app.get("/demo/token-info")
def get_token_info(token: Annotated[str, Depends(get_bearer_token)]):
    print("执行路由", flush=True)
    return {"token_length": len(token)}
