"""FastAPI 应用入口。"""

from fastapi import FastAPI

from app.routers import books, users

app = FastAPI(
    title="Memory Plus API",
    description="用于学习 FastAPI 数据类型边界的内存个人书单参考实现。",
    version="0.1.0",
)

app.include_router(users.router)
app.include_router(books.router)


@app.get("/health", tags=["运维"], summary="健康检查")
async def health_check() -> dict[str, str]:
    """确认应用进程可访问。"""

    return {"status": "ok"}
