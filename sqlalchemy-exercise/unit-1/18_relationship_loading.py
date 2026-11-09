from sqlalchemy import ForeignKey, String, create_engine, delete, event
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
)

engine = create_engine("sqlite:///unit18.db", echo=True)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    autocommit = dbapi_connection.autocommit
    dbapi_connection.autocommit = True

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

    dbapi_connection.autocommit = autocommit


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    books: Mapped[list["Book"]] = relationship(back_populates="user")


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped[User] = relationship(back_populates="books")


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(Book.__table__))
    connection.execute(delete(User.__table__))

with Session(engine) as session, session.begin():
    user = User(name="小明")
    user.books.append(Book(title="Python 入门"))
    user.books.append(Book(title="Web 开发"))
    session.add(user)

with Session(engine) as session:
    loaded_user = session.get(User, 1)

    print("第一次访问前")

    """
    第一次访问 loaded_user.books 产生的 sql 语句：

    SELECT
      books.id,
      books.title,
      books.user_id
    FROM books
    WHERE books.user_id = 1
    """

    titles = [book.title for book in loaded_user.books]
    print("第一次访问后：", titles)

    print("第二次访问前")
    titles = [book.title for book in loaded_user.books]
    print("第二次访问后：", titles)


with Session(engine) as session:
    detached_user = session.get(User, 1)

try:
    print("关闭后访问未加载关系：", detached_user.books)
except Exception as error:
    print("关闭后访问异常：", type(error).__name__)


with Session(engine) as session:
    prepared_user = session.get(User, 1)
    prepared_titles = [book.title for book in prepared_user.books]

print("关闭前已加载：", prepared_titles)
print("关闭后读取普通属性：", prepared_user.name)
print("关闭后读取已加载关系：", [book.title for book in prepared_user.books])
