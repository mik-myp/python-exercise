from db import SessionLocal, engine
from relationship_models import Book, RelationshipBase
from sqlalchemy import select, text


def show_orm_columns() -> None:
    with SessionLocal() as session:
        rows = (
            session.execute(select(Book.id, Book.title).order_by(Book.id))
            .mappings()
            .all()
        )

        print("=== ORM columns ===")
        for row in rows:
            print(type(row).__name__, row["id"], row["title"])


def show_core_columns() -> None:
    books_table = RelationshipBase.metadata.tables["books"]
    with engine.connect() as connection:
        rows = (
            connection.execute(
                select(
                    books_table.c.id,
                    books_table.c.title,
                ).order_by(books_table.c.id)
            )
            .mappings()
            .all()
        )

        print("=== Core columns ===")
        for row in rows:
            print(type(row).__name__, row["id"], row["title"])


def show_text_columns() -> None:
    with engine.connect() as connection:
        rows = (
            connection.execute(text("SELECT id, title FROM books ORDER BY id"))
            .mappings()
            .all()
        )

        print("=== text columns ===")
        for row in rows:
            print(type(row).__name__, row["id"], row["title"])


try:
    show_orm_columns()
    show_core_columns()
    show_text_columns()
finally:
    engine.dispose()
