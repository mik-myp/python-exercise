from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import select

try:
    RelationshipBase.metadata.create_all(
        engine,
        tables=[Book.__table__, ReadingNote.__table__],
    )
    with SessionLocal() as session:
        existing_titles = set(
            session.scalars(
                select(Book.title).where(
                    Book.title.in_(("加载策略 A", "加载策略 B", "加载策略 C"))
                )
            ).all()
        )
        baseline_books = [
            Book(
                title="加载策略 A",
                notes=[
                    ReadingNote(content="A-1", rating=2),
                    ReadingNote(content="A-2", rating=3),
                ],
            ),
            Book(
                title="加载策略 B",
                notes=[
                    ReadingNote(content="B-1", rating=5),
                    ReadingNote(content="B-2", rating=4),
                ],
            ),
            Book(
                title="加载策略 C",
                notes=[
                    ReadingNote(content="C-1", rating=5),
                    ReadingNote(content="C-2", rating=5),
                ],
            ),
        ]
        new_books = [book for book in baseline_books if book.title not in existing_titles]
        if new_books:
            session.add_all(new_books)
            session.commit()

    with SessionLocal() as session:
        statement = select(Book).order_by(Book.id.desc())
        books = session.scalars(statement).all()

        for book in books:
            print("书的标题：", book.title)
            for note in book.notes:
                print("笔记：", note.id, note.book_id, note.content)

finally:
    engine.dispose()
