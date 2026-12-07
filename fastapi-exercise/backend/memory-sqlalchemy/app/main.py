from typing import Annotated

from fastapi import FastAPI, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.routers import auth, chat, entries, notes, tags
from app.schemas import NoQuery

app = FastAPI(title="Memory v2")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["WWW-Authenticate"],
)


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


@app.get(
    "/api/v2/health",
    status_code=status.HTTP_200_OK,
)
def check_health(
    query: Annotated[NoQuery, Query()],
):
    """健康检查：确认应用可正常响应，不耦合数据库查询。"""
    return {"status": "ok", "version": "v2"}


app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
app.include_router(notes.router)
app.include_router(chat.router)
