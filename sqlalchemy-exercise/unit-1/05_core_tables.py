from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, text
from sqlalchemy.exc import IntegrityError

# MetaData/Table/Column 先登记 Python 元数据，不连接数据库。
engine = create_engine("sqlite:///unit05.db", echo=True)

metadata = MetaData()

books = Table(
    "books",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False, unique=True),
    Column("author", String(100), nullable=False),
)

print("已登记的表：", list(metadata.tables))
print("所有列：", list(books.c.keys()))
print("书名列：", books.c.title)
print("书名类型：", books.c.title.type)
print("书名允许 NULL：", books.c.title.nullable)
print("主键：", books.primary_key.columns.keys())

metadata.create_all(engine)

# create_all() 只创建缺失的表，不会把已有表修改成最新定义。

with engine.begin() as connection:
    # 先清空数据，保证唯一约束实验每次从同一起点开始。
    connection.execute(text("DELETE FROM books"))

    connection.execute(
        text("INSERT INTO books (title, author) VALUES (:title, :author)"),
        {"title": "", "author": "示例作者"},
    )


try:
    # 空字符串不是 NULL；第二个相同空字符串会触发唯一约束。
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO books (title, author) VALUES (:title, :author)"),
            {"title": "", "author": "另一位作者"},
        )
except IntegrityError as error:
    print("重复书名被拒绝：", type(error.orig).__name__)


with engine.begin() as connection:
    titles = connection.execute(text("SELECT title FROM books")).scalars().all()


print("数据库中的书名：", titles)
