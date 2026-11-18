from typing import Annotated

from fastapi import Depends, FastAPI, Header

app = FastAPI()


def get_authorization(
    authorization: Annotated[str | None, Header()] = None,
) -> str | None:
    print("1：进入依赖", flush=True)
    return authorization


@app.get("/demo/has-authorization")
def read_authorization(
    authorization: Annotated[str | None, Depends(get_authorization)],
):
    print("2：执行路由", flush=True)
    return {"has_header": authorization is not None}
