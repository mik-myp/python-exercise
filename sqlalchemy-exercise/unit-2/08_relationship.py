from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import select


def main() -> None:
    try:
        RelationshipBase.metadata.create_all(
            engine, tables=[Book.__table__, ReadingNote.__table__]
        )

        with SessionLocal() as session:
            book = Book(title="SQLAlchemy 模型设计")
            book.notes = [
                ReadingNote(content="外键负责结构合法性", rating=5),
                ReadingNote(content="relationship 负责对象导航", rating=4),
            ]
            session.add(book)
            session.commit()

        with SessionLocal() as session:
            book = session.scalars(select(Book).order_by(Book.id.desc())).first()
            print(book.title)

            for note in book.notes:
                print("-", note.id, note.book_id, note.content)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
