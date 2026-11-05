from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError

# update/delete 都必须先构造语句，再交给连接执行。
engine = create_engine("sqlite:///unit08.db", echo=True)

metadata = MetaData()
books = Table(
    "books",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False, unique=True),
    Column("author", String(100), nullable=False),
    Column("score", Integer, nullable=False),
)

metadata.create_all(engine)

"""
delete_statement 对应的 sql 语句：

DELETE FROM books
"""
delete_statement = delete(books)

"""
insert_statement 对应的 sql 语句：

INSERT INTO books (title, author, score)
VALUES
  ('Python 入门', '甲', 80),
  ('Web 开发', '甲', 90),
  ('SQL 指南', '乙', 95)
"""
insert_statement = insert(books)

with engine.begin() as connection:
    connection.execute(delete_statement)

    connection.execute(
        insert_statement,
        [
            {"title": "Python 入门", "author": "甲", "score": 80},
            {"title": "Web 开发", "author": "甲", "score": 90},
            {"title": "SQL 指南", "author": "乙", "score": 95},
        ],
    )


"""
statement 对应的 sql 语句：

UPDATE books 
SET score = 85 
WHERE books.title = 'Python 入门'
"""
statement = update(books).where(books.c.title == "Python 入门").values(score=85)

with engine.begin() as connection:
    # rowcount 表示 WHERE 匹配的行数，不保证值真的发生变化。
    result = connection.execute(statement)
    print("更新匹配行数：", result.rowcount)

"""
statement 对应的 sql 语句：

SELECT 
  books.title, 
  books.score 
FROM books 
ORDER BY books.id
"""
statement = select(books.c.title, books.c.score).order_by(books.c.id)

with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("更新后的数据：", rows)


"""
statement 对应的 sql 语句：

UPDATE books 
SET score = 85 
WHERE books.title = 'Python 入门'
"""
statement = update(books).where(books.c.title == "Python 入门").values(score=85)

with engine.begin() as connection:
    # 相同值更新仍可能匹配一行；不能用 rowcount 判断“实际改变”。
    result = connection.execute(statement)
    print("相同值更新的匹配行数：", result.rowcount)

"""
statement 对应的 sql 语句：

UPDATE books 
SET score = 100 
WHERE books.title = '不存在的书'
"""
statement = update(books).where(books.c.title == "不存在的书").values(score=100)

with engine.begin() as connection:
    result = connection.execute(statement)
    print("不存在目标的匹配行数：", result.rowcount)


"""
statement 对应的 sql 语句：

DELETE FROM books 
WHERE books.title = 'Web 开发'
"""
statement = delete(books).where(books.c.title == "Web 开发")

with engine.begin() as connection:
    # delete 删除数据行，不删除表结构。
    result = connection.execute(statement)
    print("删除匹配行数：", result.rowcount)

"""
statement 对应的 sql 语句：

SELECT 
  books.title 
FROM books 
ORDER BY books.id
"""
statement = select(books.c.title).order_by(books.c.id)

with engine.connect() as connection:
    titles = connection.execute(statement).scalars().all()

print("删除后的书名：", titles)


"""
statement 对应的 sql 语句：

UPDATE books 
SET score = 100 
WHERE books.title = 'Python 入门'
"""
statement = (
    update(books).where(books.c.title == "Python 入门").values(score=100)
)

"""
conflict_statement 对应的 sql 语句：

UPDATE books 
SET title = 'SQL 指南' 
WHERE books.title = 'Python 入门'
"""
conflict_statement = (
    update(books).where(books.c.title == "Python 入门").values(title="SQL 指南")
)

try:
    # 第二条更新触发唯一约束；两条更新属于同一事务，整组回滚。
    with engine.begin() as connection:
        connection.execute(statement)
        connection.execute(conflict_statement)
except IntegrityError as error:
    print("更新失败：", type(error).__name__)


"""
statement 对应的 sql 语句：

SELECT 
  books.title, 
  books.score 
FROM books 
WHERE books.title = 'Python 入门'
"""
statement = (
    select(books.c.title, books.c.score).where(books.c.title == "Python 入门")
)

with engine.connect() as connection:
    row = connection.execute(statement).one_or_none()

print("失败事务后的记录：", row)
