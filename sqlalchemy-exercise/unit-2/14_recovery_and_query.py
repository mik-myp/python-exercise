from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

RelationshipBase.metadata.create_all(
    engine, tables=[Book.__table__, ReadingNote.__table__]
)

with SessionLocal() as session:
    try:
        book = Book(title="恢复后查询基准书")
        session.add(book)
        session.commit()

        note1 = ReadingNote(book_id=book.id, content="恢复前合法笔记", rating=5)
        session.add(note1)
        session.commit()

        note2 = ReadingNote(book_id=book.id, content="失败后不应存在", rating=999)
        session.add(note2)
        session.commit()
    except IntegrityError as error:
        print(error.orig)
        session.rollback()

    finally:
        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == book.id)
        ).all()

        print("笔记数量：", len(notes))

        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")

        engine.dispose()

with SessionLocal() as session:
    book = session.scalars(select(Book).where(Book.id == book.id)).one_or_none()
    if book:
        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == book.id)
        ).all()

        print("笔记数量：", len(notes))

        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")
    else:
        print("数据库中不存在 “恢复后查询基准书” ")
