from uuid import uuid4

from constraint_models import SourceNote
from db import SessionLocal, engine
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert


def main() -> None:
    source_url = f"https://example.com/on-conflict-{uuid4()}"

    with engine.begin() as connection:
        statement = (
            insert(SourceNote.__table__)
            .values(
                book_title="PostgreSQL 方言",
                content="相同 URL 冲突时跳过",
                source_url=source_url,
            )
            .on_conflict_do_nothing(index_elements=["source_url"])
            .returning(SourceNote.__table__.c.id)
        )

        first_row = connection.execute(statement).fetchone()
        second_row = connection.execute(statement).fetchone()

    with SessionLocal() as session:
        count = session.scalar(
            select(func.count())
            .select_from(SourceNote)
            .where(SourceNote.source_url == source_url)
        )
        print("第一次返回的 id：", first_row)
        print("第二次返回的结果：", second_row)
        print("该 URL 最终行数：", count)


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
