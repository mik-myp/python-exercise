import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

load_dotenv(Path(__file__).parent / ".env")

ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
REQUIRED_DATABASE = "sqlalchemy_stage2"


def validate_stage2_database_url(raw_url: str) -> str:
    url = make_url(raw_url)
    if (
        url.get_backend_name() != "postgresql"
        or url.database != REQUIRED_DATABASE
        or url.host not in ALLOWED_HOSTS
    ):
        raise RuntimeError(
            f"拒绝连接：unit-2 仅允许连接本机 PostgreSQL 专用练习库 {REQUIRED_DATABASE}。"
        )
    return raw_url


database_url = validate_stage2_database_url(os.environ["DATABASE_URL"])
echo = os.getenv("DATABASE_ECHO", "false").strip().lower() in {"1", "true", "yes", "on"}

engine = create_engine(database_url, echo=echo)
SessionLocal = sessionmaker(bind=engine)

__all__ = ["SessionLocal", "engine", "validate_stage2_database_url"]
