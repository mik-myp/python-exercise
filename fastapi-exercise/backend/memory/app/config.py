import os
from dataclasses import dataclass

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


@dataclass(frozen=True)
class Settings:
    """应用运行配置（不可变，启动时校验）。"""

    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_seconds: int = 1800
    cors_allowed_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS


def load_settings() -> Settings:
    """从环境变量加载配置；缺少 SECRET_KEY 时启动即失败。"""
    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("缺少 SECRET_KEY 环境变量")
    return Settings(secret_key=secret_key)
