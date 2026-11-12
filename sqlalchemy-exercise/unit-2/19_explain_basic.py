from db import SessionLocal, engine
from relationship_models import Book, ReadingNote
from sqlalchemy import select, text
from sqlalchemy.orm import Session


def explain(session: Session, title: str, statement) -> None:
    sql = statement.compile(compile_kwargs={"literal_binds": True})
    plan = session.execute(text(f"EXPLAIN {sql}")).all()
    print(f"==={title}===")
    for row in plan:
        print(row[0])


try:
    with SessionLocal() as session:
        statement = select(Book).where(Book.title == "加载策略 A")
        explain(session, "按标题查书", statement)
        statement = select(Book).where(Book.id == 1)
        explain(session, "按主键查书", statement)
        statement = select(ReadingNote).where(ReadingNote.book_id == 1)
        explain(session, "按外键查笔记", statement)


finally:
    engine.dispose()
