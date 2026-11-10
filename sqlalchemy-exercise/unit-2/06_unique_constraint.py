from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from db import SessionLocal, engine
from constraint_models import ConstraintBase, SourceNote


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


def main() -> None:
    try:
        ConstraintBase.metadata.create_all(engine, tables=[SourceNote.__table__])

        with SessionLocal() as session:
            source_url = f"https://example.com/stage2-unique-{uuid4()}"
            insert(session, source_url)
            insert(session, source_url)
    except IntegrityError as error:
        session.rollback()
        print("唯一约束拦截：", error.orig)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
