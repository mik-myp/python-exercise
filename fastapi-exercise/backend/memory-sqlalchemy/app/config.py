import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def check_bool(value: str | None, default=False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    database_echo: bool = False
    jwt_algorithm: str = "HS256"
    access_token_expire_seconds: int = 1800
    cors_allowed_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )


def load_database_url() -> str:
    database_url = (os.getenv("DATABASE_URL") or "").strip()
    if not database_url:
        raise RuntimeError("DATABASE_URL 不存在")
    return database_url


def load_settings() -> Settings:
    database_url = load_database_url()
    secret_key = (os.getenv("SECRET_KEY") or "").strip()
    if not secret_key:
        raise RuntimeError("SECRET_KEY 不存在")
    database_echo = check_bool(os.getenv("DATABASE_ECHO"))

    return Settings(
        database_url=database_url,
        secret_key=secret_key,
        database_echo=database_echo,
    )
