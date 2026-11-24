from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def import_book_with_notes(
    session: Session,
    *,
    title: str,
    notes_data: list[tuple[str, int]],
) -> Book:
    book = Book(title=title)
    book.notes = [
        ReadingNote(content=content, rating=rating)
        for content, rating in notes_data
    ]
    session.add(book)
    session.commit()
    return book


try:
    RelationshipBase.metadata.create_all(
        engine, tables=[Book.__table__, ReadingNote.__table__]
    )

    with SessionLocal() as session:
        try:
            import_book_with_notes(
                session,
                title="单事务成功",
                notes_data=[
                    ("事务内第一条", 5),
                    ("事务内第二条", 4),
                ],
            )

            import_book_with_notes(
                session,
                title="单事务失败",
                notes_data=[
                    ("会失败的第一条", 5),
                    ("非法评分", 999),
                ],
            )

        except IntegrityError:
            session.rollback()
finally:
    engine.dispose()
