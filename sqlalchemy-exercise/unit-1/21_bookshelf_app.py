import os
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    UniqueConstraint,
    Uuid,
    create_engine,
    event,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    metadata = MetaData(
        schema="unit21"
        if os.getenv("RUN_POSTGRES") == "1"
        and os.getenv("DATABASE_URL", "").startswith("postgresql")
        else None
    )


def new_id() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    entries: Mapped[list["BookshelfEntry"]] = relationship(back_populates="user")


class Book(Base):
    __tablename__ = "books"

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    entries: Mapped[list["BookshelfEntry"]] = relationship(back_populates="book")

    __table_args__ = (UniqueConstraint("title", "author", name="uq_book_title_author"),)


class BookshelfEntry(Base):
    __tablename__ = "bookshelf_entries"

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=new_id
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    book_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("books.id", ondelete="RESTRICT"),
    )
    status: Mapped[str] = mapped_column(String(20), default="want")
    rating: Mapped[int | None]
    started_at: Mapped[date | None]
    finished_at: Mapped[date | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    user: Mapped[User] = relationship(back_populates="entries")
    book: Mapped[Book] = relationship(back_populates="entries")

    __table_args__ = (
        UniqueConstraint("user_id", "book_id", name="uq_entry_user_book"),
        CheckConstraint(
            "status IN ('want', 'reading', 'finished')",
            name="ck_entry_status",
        ),
        CheckConstraint(
            "rating IS NULL OR rating BETWEEN 1 AND 5",
            name="ck_entry_rating",
        ),
    )


if os.getenv("RUN_POSTGRES") == "1":
    url = os.environ["DATABASE_URL"]
else:
    url = "sqlite:///unit21.db"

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


if engine.dialect.name == "postgresql":
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA IF EXISTS unit21 CASCADE"))
        connection.execute(text("CREATE SCHEMA unit21"))

Base.metadata.create_all(engine)


def create_user(username: str, password_hash: str) -> str:
    with Session(engine) as session, session.begin():
        user = User(username=username, password_hash=password_hash)
        session.add(user)
        session.flush()
        return user.id


def add_to_shelf(
    user_id: str,
    title: str,
    author: str,
    status: str = "want",
    rating: int | None = None,
) -> str:
    with Session(engine) as session, session.begin():
        user = session.get(User, user_id)
        if user is None:
            raise ValueError("用户不存在")

        book = session.scalars(
            select(Book).where(Book.title == title, Book.author == author)
        ).one_or_none()

        if book is None:
            book = Book(title=title, author=author)
            session.add(book)
            session.flush()

        entry = BookshelfEntry(user=user, book=book, status=status, rating=rating)
        session.add(entry)
        session.flush()
        return entry.id


def find_user_id(username: str) -> str | None:
    with Session(engine) as session:
        return session.scalars(
            select(User.id).where(User.username == username)
        ).one_or_none()


def find_entry_id(user_id: str, title: str, author: str) -> str | None:
    with Session(engine) as session:
        return session.scalars(
            select(BookshelfEntry.id)
            .join(BookshelfEntry.book)
            .where(
                BookshelfEntry.user_id == user_id,
                Book.title == title,
                Book.author == author,
            )
        ).one_or_none()


def update_entry(
    user_id: str,
    entry_id: str,
    changes: dict[str, object],
) -> dict:
    allowed_fields = {"status", "rating", "started_at", "finished_at"}
    if unknown_fields := changes.keys() - allowed_fields:
        raise ValueError(f"不允许修改：{sorted(unknown_fields)}")

    with Session(engine) as session, session.begin():
        entry = session.scalars(
            select(BookshelfEntry).where(
                BookshelfEntry.id == entry_id,
                BookshelfEntry.user_id == user_id,
            )
        ).one_or_none()

        if entry is None:
            raise ValueError("书架记录不存在")

        for field_name, value in changes.items():
            setattr(entry, field_name, value)

        session.flush()
        return {
            "entry_id": entry.id,
            "title": entry.book.title,
            "author": entry.book.author,
            "status": entry.status,
            "rating": entry.rating,
            "started_at": entry.started_at,
            "finished_at": entry.finished_at,
        }


def remove_from_shelf(user_id: str, entry_id: str) -> None:
    with Session(engine) as session, session.begin():
        entry = session.scalars(
            select(BookshelfEntry).where(
                BookshelfEntry.id == entry_id,
                BookshelfEntry.user_id == user_id,
            )
        ).one_or_none()

        if entry is None:
            raise ValueError("书架记录不存在")

        session.delete(entry)


def list_shelf(user_id: str) -> list[dict]:
    with Session(engine) as session:
        entries = session.scalars(
            select(BookshelfEntry)
            .where(BookshelfEntry.user_id == user_id)
            .order_by(BookshelfEntry.created_at)
        ).all()

        return [
            {
                "entry_id": entry.id,
                "title": entry.book.title,
                "author": entry.book.author,
                "status": entry.status,
                "rating": entry.rating,
                "started_at": entry.started_at,
                "finished_at": entry.finished_at,
            }
            for entry in entries
        ]


first_user_id = find_user_id("小明") or create_user("小明", "demo-password-hash")
try:
    first_entry_id = find_entry_id(first_user_id, "Python 入门", "甲")

    if first_entry_id is None:
        first_entry_id = add_to_shelf(
            first_user_id,
            "Python 入门",
            "甲",
            status="reading",
            rating=4,
        )

    print("用户 ID：", first_user_id)
    print("书架记录 ID：", first_entry_id)
    print("当前书架：", list_shelf(first_user_id))

    print(
        "更新状态：",
        update_entry(first_user_id, first_entry_id, {"status": "finished"}),
    )
    print(
        "清空评分：",
        update_entry(first_user_id, first_entry_id, {"rating": None}),
    )

    second_user_id = find_user_id("小红") or create_user("小红", "demo-password-hash")
    second_entry_id = find_entry_id(second_user_id, "Python 入门", "甲")

    if second_entry_id is None:
        second_entry_id = add_to_shelf(
            second_user_id,
            "Python 入门",
            "甲",
            status="want",
            rating=5,
        )

    print("小红的书架：", list_shelf(second_user_id))

    remove_from_shelf(first_user_id, first_entry_id)

    print("小明删除后的书架：", list_shelf(first_user_id))
    print("小红的书架仍保留：", list_shelf(second_user_id))

    with Session(engine) as session:
        shared_book = session.scalars(
            select(Book).where(Book.title == "Python 入门", Book.author == "甲")
        ).one_or_none()

    print("共享书目仍存在：", shared_book is not None)

    try:
        add_to_shelf(second_user_id, "Python 入门", "甲")
    except IntegrityError as error:
        print("重复收藏被拒绝：", type(error.orig).__name__)

    try:
        add_to_shelf(second_user_id, "非法评分示例", "乙", rating=6)
    except IntegrityError as error:
        print("非法评分被拒绝：", type(error.orig).__name__)

    try:
        add_to_shelf(new_id(), "不存在用户示例", "丙")
    except ValueError as error:
        print("不存在用户被拒绝：", error)

    print("失败后小红书架：", list_shelf(second_user_id))

    with Session(engine) as session:
        invalid_book = session.scalars(
            select(Book).where(Book.title == "非法评分示例", Book.author == "乙")
        ).one_or_none()

    print("失败事务未留下书目：", invalid_book is None)

    with Session(engine) as session:
        try:
            session.add(
                BookshelfEntry(
                    user_id=new_id(),
                    book_id=new_id(),
                    status="want",
                )
            )
            session.flush()
        except IntegrityError as error:
            print("错误外键被拒绝：", type(error.orig).__name__)
            session.rollback()

        print("回滚后小红仍可查询：", session.get(User, second_user_id))
finally:
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS unit21 CASCADE"))
