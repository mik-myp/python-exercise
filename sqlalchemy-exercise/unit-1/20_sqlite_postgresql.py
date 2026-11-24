# 第二遍：真实换库执行；第一遍的“编译对照（不连库）”见 20a_compile_comparison.py。
import os
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    MetaData,
    String,
    create_engine,
    event,
    insert,
    select,
)
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.schema import CreateTable
from sqlalchemy.sql import text


class Base(DeclarativeBase):
    metadata = MetaData(
        schema="unit20"
        if os.getenv("RUN_POSTGRES") == "1"
        and os.getenv("DATABASE_URL", "").startswith("postgresql")
        else None
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str] = mapped_column(String(100))


def create_database_engine(url: str):
    engine = create_engine(url, echo=True)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            autocommit = dbapi_connection.autocommit
            dbapi_connection.autocommit = True

            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

            dbapi_connection.autocommit = autocommit

    return engine


if os.getenv("RUN_POSTGRES") == "1":
    from sqlalchemy.engine import make_url

    url = os.environ["DATABASE_URL"]
    parsed_url = make_url(url)
    if (
        parsed_url.get_backend_name() != "postgresql"
        or parsed_url.host not in {"localhost", "127.0.0.1", "::1"}
        or parsed_url.database in {None, "", "postgres", "memory_v2", "memory_v2_test"}
    ):
        raise RuntimeError(
            "拒绝连接：RUN_POSTGRES=1 仅允许连接本机 PostgreSQL 独立练习库（禁止系统库与业务保留库）。"
        )
else:
    url = "sqlite:///unit20.db"
engine = create_database_engine(url)

print("方言：", engine.dialect.name)
print("驱动：", engine.dialect.driver)
print("占位符风格：", engine.dialect.paramstyle)
print("String 翻译：", User.__table__.c.name.type.compile(engine.dialect))
print("DateTime 翻译：", User.__table__.c.created_at.type.compile(engine.dialect))

"""
statement 在两个方言中的查询结构：

SQLite:
SELECT
  users.id,
  users.name,
  users.created_at
FROM users
WHERE users.name = ?

PostgreSQL:
SELECT
  users.id,
  users.name,
  users.created_at
FROM users
WHERE users.name = %(name_1)s
"""
statement = select(User).where(User.name == "小明")
print("查询语句：", statement.compile(dialect=engine.dialect))


for dialect_name, dialect in {
    "SQLite": sqlite.dialect(),
    "PostgreSQL": postgresql.dialect(),
}.items():
    print(f"{dialect_name} 类型翻译：")
    print("  主键：", User.__table__.c.id.type.compile(dialect))
    print("  名称：", User.__table__.c.name.type.compile(dialect))
    print("  时间：", User.__table__.c.created_at.type.compile(dialect))
    print(
        "  查询：",
        statement.compile(dialect=dialect),
    )


if engine.dialect.name == "sqlite":
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with engine.begin() as connection:
        insert_statement = insert(User.__table__)
        connection.execute(
            insert_statement,
            {"name": "小明"},
        )

    try:
        with engine.begin() as connection:
            long_name_statement = insert(User.__table__)
            connection.execute(
                long_name_statement,
                {"name": "x" * 21},
            )
    except IntegrityError as error:
        print("超长名称被拒绝：", type(error.orig).__name__)
    else:
        print("SQLite 接受超长 VARCHAR：是")

    with engine.connect() as connection:
        created_at_statement = select(User.created_at).where(User.name == "小明")
        created_at = connection.execute(
            created_at_statement
        ).scalar_one()
        print("SQLite 时间值：", created_at)
        print("SQLite 时间带时区：", created_at.tzinfo is not None)

    try:
        with engine.begin() as connection:
            invalid_note_statement = insert(Note.__table__)
            connection.execute(
                invalid_note_statement,
                {"user_id": 999, "content": "无效引用"},
            )
    except IntegrityError as error:
        print("SQLite 拒绝无效外键：", type(error.orig).__name__)
    else:
        print("SQLite 接受无效外键：是")


if engine.dialect.name == "postgresql":
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS unit20 CASCADE"))
            connection.execute(text("CREATE SCHEMA unit20"))

        Base.metadata.create_all(engine)

        with engine.begin() as connection:
            postgres_insert_statement = insert(User.__table__)
            connection.execute(
                postgres_insert_statement,
                {"name": "小明"},
            )

        try:
            with engine.begin() as connection:
                postgres_long_name_statement = insert(User.__table__)
                connection.execute(
                    postgres_long_name_statement,
                    {"name": "x" * 21},
                )
        except DataError as error:
            print("PostgreSQL 拒绝超长 VARCHAR：", type(error.orig).__name__)
        else:
            print("PostgreSQL 接受超长 VARCHAR：是")

        with engine.connect() as connection:
            postgres_created_at_statement = (
                select(User.created_at).where(User.name == "小明")
            )
            created_at = connection.execute(
                postgres_created_at_statement
            ).scalar_one()
            print("PostgreSQL 时间值：", created_at)
            print("PostgreSQL 时间带时区：", created_at.tzinfo is not None)

        print(
            "PostgreSQL 建表语句：",
            CreateTable(User.__table__).compile(dialect=engine.dialect),
        )

        try:
            with engine.begin() as connection:
                postgres_invalid_note_statement = insert(Note.__table__)
                connection.execute(
                    postgres_invalid_note_statement,
                    {"user_id": 999, "content": "无效引用"},
                )
        except IntegrityError as error:
            print("PostgreSQL 拒绝无效外键：", type(error.orig).__name__)
        else:
            print("PostgreSQL 接受无效外键：是")
    finally:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS unit20 CASCADE"))
