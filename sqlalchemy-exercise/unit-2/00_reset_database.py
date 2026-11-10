from sqlalchemy import inspect, text

from constraint_models import ConstraintBase
from db import engine
from intro_models import IntroBase
from relationship_models import RelationshipBase


def reset_database(engine_instance) -> None:
    metadata_objects = [
        RelationshipBase.metadata,
        ConstraintBase.metadata,
        IntroBase.metadata,
    ]
    table_names = [
        table.name
        for metadata in metadata_objects
        for table in reversed(metadata.sorted_tables)
    ]

    with engine_instance.begin() as connection:
        for table_name in table_names:
            connection.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))


def main() -> None:
    try:
        reset_database(engine)
        inspector = inspect(engine)
        print("当前表：", inspector.get_table_names())
        print("数据库已重置，可以从 01 开始重放。")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
