from collections.abc import Iterator
from contextlib import contextmanager

from db import SessionLocal, engine
from relationship_models import Book
from sqlalchemy import Engine, event, select
from sqlalchemy.orm import Session, joinedload, selectinload


@contextmanager
def count_queries(target_engine: Engine) -> Iterator[list[str]]:
    statements: list[str] = []

    def _listener(_conn, _cursor, statement: str, _params, _context, _executemany) -> None:
        statements.append(statement)

    event.listen(target_engine, "before_cursor_execute", _listener)
    try:
        yield statements
    finally:
        event.remove(target_engine, "before_cursor_execute", _listener)


def load_books_only(session: Session) -> list[Book]:
    return list(session.scalars(select(Book).order_by(Book.id.desc())).all())


def load_books_with_notes(session: Session) -> list[Book]:
    return list(
        session.scalars(
            select(Book).options(selectinload(Book.notes)).order_by(Book.id.desc())
        ).all()
    )


def load_book_and_notes_by_id(session: Session, book_id: int) -> Book | None:
    return (
        session.scalars(
            select(Book).options(joinedload(Book.notes)).where(Book.id == book_id)
        )
        .unique()
        .one_or_none()
    )


try:
    target_book_id: int | None = None

    with count_queries(engine) as sql_list_1, SessionLocal() as session:
        books1 = load_books_only(session)
        if books1:
            target_book_id = books1[-1].id
        print("=== 策略1：只查询书籍 ===")
        print("实测 SQL 条数：", len(sql_list_1))
        print("书籍数量：", len(books1))
        for item in books1:
            print(f"- {item.title}")

    with count_queries(engine) as sql_list_2, SessionLocal() as session:
        books2 = load_books_with_notes(session)
        print("=== 策略2：selectinload 加载笔记 ===")
        print("实测 SQL 条数：", len(sql_list_2))
        print("书籍数量：", len(books2))
        for item in books2:
            print(f"- {item.title}")
            for note in item.notes:
                print(f"  - {note.content}")

    if target_book_id is not None:
        with count_queries(engine) as sql_list_3, SessionLocal() as session:
            book = load_book_and_notes_by_id(session, target_book_id)
            print("=== 策略3：joinedload 按主键查询指定书 ===")
            print("实测 SQL 条数：", len(sql_list_3))
            print("书籍数量：", 1 if book is not None else 0)
            if book is not None:
                print(f"- {book.title}")
                for note in book.notes:
                    print(f"  - {note.content}")

finally:
    engine.dispose()
