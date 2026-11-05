from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    func,
    insert,
    select,
)

# score 允许 NULL，用于对比 count() 与 count(score) 的统计口径。
engine = create_engine("sqlite:///unit07.db", echo=True)

metadata = MetaData()

books = Table(
    "books",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False),
    Column("author", String(100), nullable=False),
    Column("score", Integer),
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
  ('Web 开发', '甲', 90),
  ('SQL 指南', '乙', 95),
  ('未评分笔记', '乙', NULL)
"""
statement = insert(books)

with engine.begin() as connection:
    connection.execute(delete_statement)

    connection.execute(
        statement,
        [
            {"title": "Python 入门", "author": "甲", "score": 80},
            {"title": "Web 开发", "author": "甲", "score": 90},
            {"title": "SQL 指南", "author": "乙", "score": 95},
            {"title": "未评分笔记", "author": "乙", "score": None},
        ],
    )

"""
statement 对应的 sql 语句：

SELECT 
  count(*) AS row_count, 
  count(books.score) AS score_count, 
  avg(books.score) AS average_score 
FROM books 
"""
statement = select(
    func.count().label("row_count"),
    func.count(books.c.score).label("score_count"),
    func.avg(books.c.score).label("average_score"),
).select_from(books)

# 全表聚合没有 GROUP BY 时通常返回一行。
with engine.connect() as connection:
    row = connection.execute(statement).one()


print("全表统计：", row)
print("行数：", row.row_count)
print("非 NULL 评分数：", row.score_count)
print("平均分：", row.average_score)


"""
statement 对应的 sql 语句：

SELECT 
  books.author, 
  count(*) AS book_count, 
  count(books.score) AS score_count, 
  avg(books.score) AS average_score 
FROM books 
GROUP BY books.author
ORDER BY books.author
"""
statement = (
    select(
        books.c.author,
        func.count().label("book_count"),
        func.count(books.c.score).label("score_count"),
        func.avg(books.c.score).label("average_score"),
    )
    .group_by(books.c.author)
    .order_by(books.c.author)
)

# GROUP BY 把结果粒度改为“每个作者一行”。
with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("按作者统计：", rows)

"""
statement 对应的 sql 语句：

SELECT 
  books.author, 
  count(books.score) AS score_count 
FROM books 
GROUP BY books.author
HAVING count(books.score) >= 2
"""
statement = (
    select(books.c.author, func.count(books.c.score).label("score_count"))
    .group_by(books.c.author)
    .having(func.count(books.c.score) >= 2)
)

# WHERE 先筛原始行，HAVING 在聚合后筛组。
with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("至少两本评分书的作者：", rows)


"""
statement 对应的 sql 语句：

SELECT 
  books.author, 
  count(books.score) AS high_score_count 
FROM books 
WHERE books.score >= 80
GROUP BY books.author
HAVING count(books.score) >= 2
"""
statement = (
    select(books.c.author, func.count(books.c.score).label("high_score_count"))
    .where(books.c.score >= 80)
    .group_by(books.c.author)
    .having(func.count(books.c.score) >= 2)
)

with engine.connect() as connection:
    rows = connection.execute(statement).all()

print("至少两本 80 分以上书的作者：", rows)
