from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas import NoQuery

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
def check_health(_query: Annotated[NoQuery, Query()]) -> dict[str, str]:
    """返回服务健康状态与 API 版本。"""
    return {"status": "ok", "version": "v1"}
