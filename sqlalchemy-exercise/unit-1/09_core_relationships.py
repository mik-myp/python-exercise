from sqlalchemy import (
    Column,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    event,
    insert,
    select,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

# SQLite 默认不执行外键约束，需要为每条新连接开启 PRAGMA。
engine = create_engine("sqlite:///unit09.db", echo=True)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    # 事件发生在底层 DBAPI 连接建立时，因此操作驱动连接而不是 SQLAlchemy Connection。
    autocommit = dbapi_connection.autocommit
    dbapi_connection.autocommit = True

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

    dbapi_connection.autocommit = autocommit


metadata = MetaData()

users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(50), nullable=False, unique=True),
)

books = Table(
    "books",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
)

print("books 的外键定义：", list(books.c.user_id.foreign_keys))

# create_all() 会按依赖顺序建表；外键由数据库执行，不是 Python 查重。
metadata.create_all(engine)


with engine.begin() as connection:
    # 先删子表再删父表，避免重置数据时被外键阻止。
    connection.execute(delete(books))
    connection.execute(delete(users))
    connection.execute(insert(users), [{"id": 1, "name": "小明"}])
    connection.execute(
        insert(books),
        [{"title": "合法书籍", "user_id": 1}],
    )

try:
    # 999 不存在于 users.id，数据库拒绝这条引用并回滚当前事务。
    with engine.begin() as connection:
        connection.execute(
            insert(books),
            [{"title": "不存在的用户", "user_id": 999}],
        )
except IntegrityError as error:
    print("非法引用被拒绝：", type(error.orig).__name__)

with engine.connect() as connection:
    enabled = connection.execute(text("PRAGMA foreign_keys")).scalar_one()
    rows = connection.execute(select(books.c.title, books.c.user_id)).all()

print("外键检查是否开启：", enabled)
print("启用外键后的数据：", rows)


try:
    # 默认 NO ACTION：用户仍被书籍引用时不能删除。
    with engine.begin() as connection:
        connection.execute(delete(users).where(users.c.id == 1))
except IntegrityError as error:
    print("删除被引用用户被拒绝：", type(error.orig).__name__)

with engine.connect() as connection:
    user_names = connection.execute(select(users.c.name)).scalars().all()
    book_titles = connection.execute(select(books.c.title)).scalars().all()

print("用户：", user_names)
print("书籍：", book_titles)
