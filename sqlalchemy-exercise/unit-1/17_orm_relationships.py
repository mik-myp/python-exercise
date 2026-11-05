from sqlalchemy import ForeignKey, String, create_engine, delete, event, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
)

engine = create_engine("sqlite:///unit17.db", echo=True)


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
    title: Mapped[str] = mapped_column(String(50), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped[User] = relationship(back_populates="books")


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(Book.__table__))
    connection.execute(delete(User.__table__))


user = User(name="小明")
book = Book(title="Python 入门")
user.books.append(book)

print("用户的书籍：", [item.title for item in user.books])
print("书籍的用户：", book.user.name)


with Session(engine) as session, session.begin():
    session.add(user)

with engine.begin() as connection:
    rows = connection.execute(
        select(Book.__table__.c.title, Book.__table__.c.user_id)
    ).all()

print("数据库中的书籍：", rows)


with Session(engine) as session:
    loaded_user = session.get(User, 1)
    titles = [book.title for book in loaded_user.books]

    print("新 Session 中用户的书籍：", titles)

    loaded_book = session.get(Book, 1)
    print("新 Session 中书籍的用户：", loaded_book.user.name)
