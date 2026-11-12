from uuid import uuid4

from db import SessionLocal, engine
from relationship_models import Book, ReadingNote
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def import_book_with_notes(
    session: Session,
    *,
    title: str,
    notes_data: list[tuple[str, int]],
) -> None:
    book = Book(
        title=title,
        notes=[
            ReadingNote(content=content, rating=rating)
            for content, rating in notes_data
        ],
    )
    session.add(book)
    session.commit()


def database_counts(session: Session, title: str) -> tuple[int, int]:
    book_count = session.scalar(
        select(func.count()).select_from(Book).where(Book.title == title)
    )
    note_count = session.scalar(
        select(func.count())
        .select_from(ReadingNote)
        .join(Book, ReadingNote.book_id == Book.id)
        .where(Book.title == title)
    )
    return book_count or 0, note_count or 0


def main() -> None:
    run_id = uuid4().hex[:8]
    success_title = f"综合成功-{run_id}"
    failure_title = f"综合失败-{run_id}"

    with SessionLocal() as session:
        import_book_with_notes(
            session,
            title=success_title,
            notes_data=[
                ("合法笔记 5 分", 5),
                ("合法笔记 4 分", 4),
            ],
        )
        try:
            import_book_with_notes(
                session,
                title=failure_title,
                notes_data=[
                    ("合法笔记 5 分", 5),
                    ("合法笔记 999 分", 999),
                ],
            )
        except IntegrityError as error:
            session.rollback()
            print("导入失败：", type(error.orig).__name__)

    with SessionLocal() as session:
        success_book_count, success_note_count = database_counts(session, success_title)
        print(f"成功场景：书{success_book_count}本，笔记{success_note_count}条")
        failure_book_count, failure_note_count = database_counts(session, failure_title)
        print(f"失败场景：书{failure_book_count}本，笔记{failure_note_count}条")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
