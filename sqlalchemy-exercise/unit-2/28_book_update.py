from uuid import uuid4

from db import SessionLocal, engine
from relationship_models import Book, ReadingNote
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload


def main() -> None:
    old_title = f"综合修改前-{uuid4().hex[:8]}"
    new_title = old_title.replace("修改前", "修改后")

    with SessionLocal() as session:
        book = Book(
            title=old_title,
            notes=[ReadingNote(content="随书保留的笔记", rating=5)],
        )
        session.add(book)
        session.commit()

    with SessionLocal() as session:
        statement = (
            select(Book).options(joinedload(Book.notes)).where(Book.title == old_title)
        )
        book = session.scalars(statement).unique().one_or_none()
        if book is None:
            print("未找到")
            return
        print("笔记数量：", len(book.notes))
        book.title = new_title
        session.commit()

    with SessionLocal() as session:
        old_title_count = session.scalar(
            select(func.count()).select_from(Book).where(Book.title == old_title)
        )
        new_title_count = session.scalar(
            select(func.count()).select_from(Book).where(Book.title == new_title)
        )
        print("旧标题数量：", old_title_count, "新标题数量：", new_title_count)


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
