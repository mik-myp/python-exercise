from typing import Annotated

from fastapi import FastAPI, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.routers import auth, chat, entries, notes, rag, tags
from app.schemas import NoQuery

app = FastAPI(title="Memory v2")
# 1. 配置 CORS 跨域白名单：
#    - allow_origins：严格按「协议 + 主机 + 端口」匹配前端源（不随便写 "*"）
#    - allow_headers：明确放行前端携带 JWT 所需的 Authorization 与 JSON 所需的 Content-Type
#    - expose_headers：把 401 的 WWW-Authenticate 响应头暴露给前端 JS 读取（否则浏览器会屏蔽）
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
    # FastAPI 默认的 422 错误详情会把用户提交的原始 "input" 字段原样返回（注册/登录密码太短时会把明文密码打在响应体和日志里）
    # 这里只保留出错位置 loc、原因 msg、错误类型 type，彻底剥离 input 防止敏感字段泄漏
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
app.include_router(rag.router)
