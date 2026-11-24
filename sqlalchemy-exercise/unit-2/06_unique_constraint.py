from uuid import uuid4

from constraint_models import ConstraintBase, SourceNote
from db import SessionLocal, engine
from sqlalchemy.exc import IntegrityError


def insert(session, source_url: str) -> None:
    note = SourceNote(
        book_title="唯一来源测试",
        content="同一个 source_url 只能出现一次",
        rating=4,
        source_url=source_url,
    )
    session.add(note)
    session.commit()
    print("插入成功：", note.id)


try:
    ConstraintBase.metadata.create_all(engine, tables=[SourceNote.__table__])

    with SessionLocal() as session:
        try:
            source_url = f"https://example.com/stage2-unique-{uuid4()}"
            insert(session, source_url)
            insert(session, source_url)
        except IntegrityError as error:
            session.rollback()
            print("唯一约束拦截：", error.orig)
finally:
    engine.dispose()
