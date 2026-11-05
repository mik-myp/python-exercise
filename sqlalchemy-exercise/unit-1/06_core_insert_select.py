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
)

# Core 语句构造器生成语句对象，执行前不访问数据库。
engine = create_engine("sqlite:///unit06.db", echo=True)

metadata = MetaData()

books = Table(
    "books",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False),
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
statement 对应的 sql 语句：

INSERT INTO books (title, author, score)
VALUES
    ('Python 入门', '甲', 80),
    ('SQL 指南', '乙', 95),
    ('Web 开发', '丙', 90)
"""
statement = insert(books)

print("插入语句：", statement)

with engine.begin() as connection:
    # 删除与插入放在同一事务，测试数据要么整体替换成功，要么整体回滚。
    connection.execute(delete_statement)

    connection.execute(
        statement,
        [
            {"title": "Python 入门", "author": "甲", "score": 80},
            {"title": "SQL 指南", "author": "乙", "score": 95},
            {"title": "Web 开发", "author": "丙", "score": 90},
        ],
    )

"""
statement 对应的 sql 语句：

SELECT 
    books.id, 
    books.title, 
    books.score 
FROM books 
WHERE books.score >= 85
ORDER BY books.score DESC, books.id
LIMIT 1 OFFSET 1
"""
statement = (
    select(books.c.id, books.c.title, books.c.score)
    .where(books.c.score >= 85)
    .order_by(books.c.score.desc(), books.c.id)
    .limit(1)
    .offset(1)
)

# offset 必须搭配稳定排序；同分时用 id 决定确定顺序。
print("查询语句：", statement)

with engine.begin() as connection:
    result = connection.execute(statement).all()

print("查询结果：", result)


"""
statement 对应的 sql 语句：

SELECT 
    books.title 
FROM books 
WHERE books.author = '甲'
ORDER BY books.score DESC
LIMIT 1
"""
statement = (
    select(books.c.title)
    .where(books.c.author == "甲")
    .order_by(books.c.score.desc())
    .limit(1)
)

with engine.begin() as connection:
    title = connection.execute(statement).scalar_one_or_none()

print("甲的最高分书目：", title)


"""
statement 对应的 sql 语句：

SELECT 
    books.title, 
    books.score 
FROM books 
WHERE books.score >= 85 AND books.author = '丙'
"""
statement = select(books.c.title, books.c.score).where(
    books.c.score >= 85, books.c.author == "丙"
)

with engine.connect() as connection:
    # 只读查询不需要提交；connect() 结束时关闭 SQLAlchemy Connection。
    # 当前数据中“丙”只有一行，因此 one_or_none() 是安全的。
    row = connection.execute(statement).one_or_none()

print("多条件查询：", row)


"""
statement 对应的 sql 语句：

SELECT 
  books.title 
FROM books 
WHERE books.author = '不存在'
LIMIT 1
"""
statement = select(books.c.title).where(books.c.author == "不存在").limit(1)

with engine.connect() as connection:
    title = connection.execute(statement).scalar_one_or_none()

print("零行查询：", title)

"""
statement 对应的 sql 语句：

SELECT 
  books.title, 
  books.score 
FROM books 
"""
statement = select(books.c.title, books.c.score)

with engine.connect() as connection:
    # 两列结果保留 Row；不要用 scalars() 把它误当单列结果。
    rows = connection.execute(statement).all()

print("多行查询：", rows)
