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
# echo 会先检查 users、books 是否存在，再按依赖顺序输出两张表的 CREATE TABLE。
metadata.create_all(engine)

"""
books_delete_statement 对应的 sql 语句：

DELETE FROM books
"""
books_delete_statement = delete(books)

"""
users_delete_statement 对应的 sql 语句：

DELETE FROM users
"""
users_delete_statement = delete(users)

"""
user_insert_statement 对应的 sql 语句：

INSERT INTO users (id, name)
VALUES (1, '小明')
"""
user_insert_statement = insert(users)

"""
book_insert_statement 对应的 sql 语句：

INSERT INTO books (title, user_id)
VALUES ('合法书籍', 1)
"""
book_insert_statement = insert(books)

with engine.begin() as connection:
    # 先删子表再删父表，避免重置数据时被外键阻止。
    connection.execute(books_delete_statement)
    connection.execute(users_delete_statement)
    connection.execute(user_insert_statement, [{"id": 1, "name": "小明"}])
    connection.execute(
        book_insert_statement,
        [{"title": "合法书籍", "user_id": 1}],
    )

"""
book_check_statement 对应的 sql 语句：

INSERT INTO books (title, user_id)
VALUES ('不存在的用户', 999)
"""
statement = insert(books)

"""
user_summary_statement 对应的 sql 语句：

SELECT 
  books.title, 
  books.user_id 
FROM books 
"""
book_check_statement = select(books.c.title, books.c.user_id)

try:
    # 999 不存在于 users.id，数据库拒绝这条引用并回滚当前事务。
    with engine.begin() as connection:
        connection.execute(
            statement,
            [{"title": "不存在的用户", "user_id": 999}],
        )
except IntegrityError as error:
    print("非法引用被拒绝：", type(error.orig).__name__)

with engine.connect() as connection:
    enabled = connection.execute(text("PRAGMA foreign_keys")).scalar_one()

    rows = connection.execute(book_check_statement).all()

print("外键检查是否开启：", enabled)
print("启用外键后的数据：", rows)


"""
book_summary_statement 对应的 sql 语句：

DELETE FROM users 
WHERE users.id = 1
"""
statement = delete(users).where(users.c.id == 1)

try:
    # 默认 NO ACTION：用户仍被书籍引用时不能删除。
    with engine.begin() as connection:
        connection.execute(statement)
except IntegrityError as error:
    print("删除被引用用户被拒绝：", type(error.orig).__name__)

"""
statement 对应的 sql 语句：

SELECT 
  users.name 
FROM users 
"""
user_summary_statement = select(users.c.name)

"""
statement 对应的 sql 语句：

SELECT 
  books.title 
FROM books 
"""
book_summary_statement = select(books.c.title)

with engine.connect() as connection:
    user_names = connection.execute(user_summary_statement).scalars().all()
    book_titles = connection.execute(book_summary_statement).scalars().all()

print("用户：", user_names)
print("书籍：", book_titles)
