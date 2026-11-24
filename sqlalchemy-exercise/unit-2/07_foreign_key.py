from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy.exc import IntegrityError

try:
    RelationshipBase.metadata.create_all(
        engine, tables=[Book.__table__, ReadingNote.__table__]
    )

    with SessionLocal() as session:
        try:
            note = ReadingNote(
                book_id=999,
                content="用于观察外键约束",
            )
            session.add(note)
            session.commit()
            print("插入成功：", note.id)
        except IntegrityError as error:
            session.rollback()
            print("外键约束拦截：", error.orig)
finally:
    engine.dispose()
