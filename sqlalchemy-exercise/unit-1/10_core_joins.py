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
    func,
    insert,
    select,
)

engine = create_engine("sqlite:///unit10.db", echo=True)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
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

metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(books))
    connection.execute(delete(users))
    connection.execute(
        insert(users),
        [
            {"id": 1, "name": "小明"},
            {"id": 2, "name": "小红"},
            {"id": 3, "name": "无书用户"},
        ],
    )
    connection.execute(
        insert(books),
        [
            {"title": "Python 入门", "user_id": 1},
            {"title": "Web 开发", "user_id": 1},
            {"title": "SQL 指南", "user_id": 2},
        ],
    )

"""
statement 对应的 sql 语句：

SELECT 
  users.name, 
  books.title 
FROM users 
JOIN books ON users.id = books.user_id 
ORDER BY books.id
"""
statement = (
    select(users.c.name, books.c.title)
    .join_from(users, books, users.c.id == books.c.user_id)
    .order_by(books.c.id)
)

with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("内连接结果：", rows)

"""
statement 对应的 sql 语句：

SELECT 
  users.name, 
  books.title 
FROM users 
LEFT OUTER JOIN books ON users.id = books.user_id 
ORDER BY users.id, books.id
"""
statement = (
    select(users.c.name, books.c.title)
    .join_from(users, books, users.c.id == books.c.user_id, isouter=True)
    .order_by(users.c.id, books.c.id)
)

with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("左外连接结果：", rows)

"""
statement 对应的 sql 语句：

SELECT 
  count(books.id) AS book_count, 
  count(users.id) AS joined_row_count, 
  count(distinct(users.id)) AS user_count 
FROM users 
LEFT OUTER JOIN books ON users.id = books.user_id
"""
statement = (
    select(
        func.count(books.c.id).label("book_count"),
        func.count(users.c.id).label("joined_row_count"),
        func.count(func.distinct(users.c.id)).label("user_count"),
    )
    .select_from(users)
    .join(books, users.c.id == books.c.user_id, isouter=True)
)

with engine.connect() as connection:
    row = connection.execute(statement).one()

print("连接后统计：", row)


"""
statement 对应的 sql 语句：

SELECT 
  users.name, 
  books.title 
FROM users 
JOIN books ON users.id = books.user_id 
WHERE users.name = '小明' 
ORDER BY books.id
"""
statement = (
    select(users.c.name, books.c.title)
    .join_from(users, books, users.c.id == books.c.user_id)
    .where(users.c.name == "小明")
    .order_by(books.c.id)
)

with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("小明的书籍：", rows)
