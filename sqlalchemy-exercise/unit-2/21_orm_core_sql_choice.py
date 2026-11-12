from db import SessionLocal, engine
from relationship_models import Book, RelationshipBase
from sqlalchemy import select, text


def show_orm() -> None:
    with SessionLocal() as session:
        books = session.scalars(select(Book).order_by(Book.id)).all()
        print("=== ORM ===")
        for book in books:
            print(type(book).__name__, book.id, book.title)


def show_core() -> None:
    books_table = RelationshipBase.metadata.tables["books"]
    with engine.connect() as connection:
        rows = (
            connection.execute(select(books_table).order_by(books_table.c.id))
            .mappings()
            .all()
        )
        print("=== Core ===")
        for row in rows:
            print(type(row).__name__, row["id"], row["title"])


def show_text_sql() -> None:
    with engine.connect() as connection:
        rows = (
            connection.execute(text("SELECT id, title FROM books ORDER BY id"))
            .mappings()
            .all()
        )
        print("=== text SQL ===")
        for row in rows:
            print(type(row).__name__, row["id"], row["title"])


try:
    show_orm()
    show_core()
    show_text_sql()
finally:
    engine.dispose()
