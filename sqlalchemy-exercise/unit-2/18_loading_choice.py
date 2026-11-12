from db import SessionLocal, engine
from relationship_models import Book
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload


def load_books_only(session: Session) -> list[Book]:
    books = session.scalars(
        select(Book).order_by(Book.id.desc())
    ).all()
    return books


def load_books_with_notes(session: Session) -> list[Book]:
    books = session.scalars(
        select(Book)
        .options(selectinload(Book.notes))
        .order_by(Book.id.desc())
    ).all()

    return books


def load_book_and_notes_by_title(session: Session, title: str) -> Book | None:
    book = (
        session.scalars(
            select(Book).options(joinedload(Book.notes)).where(Book.title == title)
        )
        .unique()
        .one_or_none()
    )

    return book


try:
    with SessionLocal() as session:
        books1 = load_books_only(session)
        print("=== 策略1：只查询书籍 ===")
        print("SQL 条数：", 1)
        print("书籍数量：", len(books1))
        for book in books1:
            print(f"- {book.title}")

        books2 = load_books_with_notes(session)
        print("=== 策略2：selectinload 加载笔记 ===")
        print("SQL 条数：", 2)
        print("书籍数量：", len(books2))
        for book in books2:
            print(f"- {book.title}")
            for note in book.notes:
                print(f"  - {note.content}")

        book = load_book_and_notes_by_title(session, "加载策略 A")
        print("=== 策略3：joinedload 查询指定书 ===")
        print("SQL 条数：", 1)
        print("书籍数量：", 1)
        if book:
            print(f"- {book.title}")
            for note in book.notes:
                print(f"  - {note.content}")

finally:
    engine.dispose()
