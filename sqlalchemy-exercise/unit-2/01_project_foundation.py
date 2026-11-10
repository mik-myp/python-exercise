import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


def main() -> None:
    load_dotenv(Path(__file__).parent / ".env")
    database_url = os.environ["DATABASE_URL"]

    engine = create_engine(database_url, echo=True)

    try:
        with engine.connect() as connection:
            statement = text("SELECT version()")
            postgres_version = connection.execute(statement).scalar_one()
            print(postgres_version)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
