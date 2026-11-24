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
            book = Book(title="分次提交问题")
            session.add(book)
            session.commit()

            note1 = ReadingNote(book_id=book.id, content="第一条笔记", rating=5)
            session.add(note1)
            session.commit()

            note2 = ReadingNote(book_id=book.id, content="第二条笔记", rating=999)
            session.add(note2)
            session.commit()

        except IntegrityError:
            session.rollback()

        notes = session.scalars(
            select(ReadingNote).where(ReadingNote.book_id == book.id)
        ).all()

        print("书籍 ID：", book.id)
        print("合法笔记数量：", len(notes))

        for note in notes:
            print(f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}")
finally:
    engine.dispose()
