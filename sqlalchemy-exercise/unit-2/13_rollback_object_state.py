from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import inspect, select

try:
    RelationshipBase.metadata.create_all(
        engine, tables=[Book.__table__, ReadingNote.__table__]
    )

    with SessionLocal() as session:
        book = Book(title="rollback状态测试")
        session.add(book)

        print("inspect(book).transient:", inspect(book).transient)
        print("inspect(book).pending:", inspect(book).pending)

        session.flush()

        print("inspect(book).persistent:", inspect(book).persistent)

        book.title = "rollback修改未提交"

        session.rollback()

        print("inspect(book).persistent:", inspect(book).persistent)

        print("book.title:", book.title)

        sql_book = session.scalars(
            select(Book).where(Book.title == book.title)
        ).one_or_none()

        if sql_book:
            print("数据库数据标题:", sql_book.title)
        else:
            print("数据库中不存在该记录")
finally:
    engine.dispose()
