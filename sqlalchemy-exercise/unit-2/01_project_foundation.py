import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

load_dotenv(Path(__file__).parent / ".env")
database_url = os.environ["DATABASE_URL"]
parsed_url = make_url(database_url)
if (
    parsed_url.get_backend_name() != "postgresql"
    or parsed_url.database != "sqlalchemy_stage2"
    or parsed_url.host not in {"localhost", "127.0.0.1", "::1"}
):
    raise RuntimeError(
        "拒绝连接：unit-2 仅允许连接本机 PostgreSQL 专用练习库 sqlalchemy_stage2。"
    )

engine = create_engine(database_url, echo=True)

try:
    with engine.connect() as connection:
        statement = text("SELECT version()")
        postgres_version = connection.execute(statement).scalar_one()
        print(postgres_version)
finally:
    engine.dispose()
