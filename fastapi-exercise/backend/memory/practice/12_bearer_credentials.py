from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

app = FastAPI()

security = HTTPBearer()


@app.get("/demo/token-info")
def get_token_info(auth: Annotated[HTTPAuthorizationCredentials, Depends(security)]):
    print("执行路由", flush=True)
    return {"scheme": auth.scheme, "token_length": len(auth.credentials)}
