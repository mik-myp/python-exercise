from sqlalchemy import select

from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError


def create_book(session: Session, *, title: str) -> Book:
    book = Book(title=title)
    session.add(book)
    session.flush()
    return book


def create_note(
    session: Session,
    *,
    book: Book,
    content: str,
    rating: int,
) -> ReadingNote:
    note = ReadingNote(book_id=book.id, content=content, rating=rating)
    session.add(note)
    session.flush()
    return note


RelationshipBase.metadata.create_all(
    engine, tables=[Book.__table__, ReadingNote.__table__]
)

with SessionLocal() as session:
    try:
        book = create_book(session, title="调用方事务")
        note1 = create_note(session, book=book, content="第一条合法笔记", rating=3)
        note2 = create_note(session, book=book, content="第二条合法笔记", rating=4)
        session.commit()

        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == book.id)
        ).all()
        print("书籍 ID：", book.id)
        print("合法笔记数量：", len(notes))

        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")
    finally:
        engine.dispose()


with SessionLocal() as session:
    try:
        book = create_book(session, title="调用方失败事务")
        note1 = create_note(session, book=book, content="第一条合法笔记", rating=3)
        note2 = create_note(session, book=book, content="第二条非法笔记", rating=499)
        session.commit()

        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == book.id)
        ).all()
        print("书籍 ID：", book.id)
        print("合法笔记数量：", len(notes))

        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")
    except IntegrityError:
        session.rollback()
    finally:
        engine.dispose()
