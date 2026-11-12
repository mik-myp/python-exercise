from db import SessionLocal, engine
from relationship_models import Book
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload


def show_books_with_notes(session: Session) -> None:
    statement = select(Book).options(selectinload(Book.notes)).order_by(Book.id)
    books = session.scalars(statement).all()
    for book in books:
        print(book.title)
        for note in book.notes:
            print(note.content, note.rating)


def show_book_columns(session: Session) -> None:
    statement = select(Book.id, Book.title).order_by(Book.id)
    rows = session.execute(statement).mappings().all()
    for row in rows:
        print(type(row).__name__, row["id"], row["title"])


def main() -> None:
    with SessionLocal() as session:
        print("=== 实体列表：书与笔记 ===")
        show_books_with_notes(session)
        print("=== 部分列：RowMapping ===")
        show_book_columns(session)


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
