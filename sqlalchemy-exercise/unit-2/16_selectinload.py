from db import SessionLocal, engine
from relationship_models import Book
from sqlalchemy import select
from sqlalchemy.orm import selectinload

try:
    with SessionLocal() as session:
        statement = (
            select(Book).options(selectinload(Book.notes)).order_by(Book.id.desc())
        )
        books = session.scalars(statement).all()

        for book in books:
            print("书的标题：", book.title)
            for note in book.notes:
                print("笔记：", note.id, note.book_id, note.content)

finally:
    engine.dispose()
