from db import SessionLocal, engine
from sqlalchemy import text


def main() -> None:
    try:
        with SessionLocal() as session:
            statement = text("SELECT current_database()")
            database_name = session.execute(statement).scalar_one()
            print(database_name)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
