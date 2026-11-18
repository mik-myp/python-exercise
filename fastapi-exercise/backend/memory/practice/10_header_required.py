from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status

app = FastAPI()


def get_required_authorization(
    authorization: Annotated[str | None, Header()] = None,
) -> str:
    print("1：进入依赖", flush=True)
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="需要认证",
            headers={"WWW-Authenticate": "Bearer"},
        )
    print("2：依赖正常返回", flush=True)
    return authorization


@app.get("/demo/header-required")
def read_required_authorization(
    authorization: Annotated[str, Depends(get_required_authorization)],
):
    print("3：执行路由", flush=True)
    return {"received": True}
