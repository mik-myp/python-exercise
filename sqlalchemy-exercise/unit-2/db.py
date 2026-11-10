import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv(Path(__file__).parent / ".env")

database_url = os.environ["DATABASE_URL"]
echo = os.getenv("DATABASE_ECHO", "false").lower() in {"1", "true", "yes"}

engine = create_engine(database_url, echo=echo)
SessionLocal = sessionmaker(bind=engine)

__all__ = ["SessionLocal", "engine"]
