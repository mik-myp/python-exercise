from sqlalchemy import inspect

from db import engine
from intro_models import BaseNote, IntroBase


def main() -> None:
    try:
        IntroBase.metadata.create_all(engine, tables=[BaseNote.__table__])
        inspector = inspect(engine)
        print("当前表：", inspector.get_table_names())
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
