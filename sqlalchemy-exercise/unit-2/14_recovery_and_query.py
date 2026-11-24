from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

try:
    RelationshipBase.metadata.create_all(
        engine, tables=[Book.__table__, ReadingNote.__table__]
    )

    with SessionLocal() as session:
        try:
            book = Book(title="恢复后查询基准书")
            session.add(book)
            session.commit()
            saved_book_id = book.id

            note1 = ReadingNote(book_id=saved_book_id, content="恢复前合法笔记", rating=5)
            session.add(note1)
            session.commit()

            note2 = ReadingNote(book_id=saved_book_id, content="失败后不应存在", rating=999)
            session.add(note2)
            session.commit()
        except IntegrityError as error:
            print(error.orig)
            session.rollback()

        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == saved_book_id)
        ).all()

        print("原 Session 恢复后笔记数量：", len(notes))
        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")

    with SessionLocal() as session:
        reloaded_book = session.get(Book, saved_book_id)
        if reloaded_book:
            notes = session.scalars(
                select(ReadingNote).where(ReadingNote.book_id == reloaded_book.id)
            ).all()

            print("新 Session 核对笔记数量：", len(notes))
            for note in notes:
                print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")
        else:
            print("数据库中不存在 “恢复后查询基准书” ")
finally:
    engine.dispose()
