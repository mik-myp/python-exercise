from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()


def get_number() -> int:
    print("1：依赖提供数字")
    return 3


@app.get("/demo/next-number")
def read_number(number: Annotated[int, Depends(get_number)]):
    print("2：路由使用文字")
    return {"next": number + 1}
