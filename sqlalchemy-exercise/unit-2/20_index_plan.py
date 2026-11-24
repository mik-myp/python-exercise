from db import engine
from index_models import IndexBase, IndexedReadingNote, IndexedReadingNoteNotBookId
from sqlalchemy import insert, select, text
from sqlalchemy.engine import Connection


def explain(connection: Connection, title: str, statement) -> None:
    sql = statement.compile(compile_kwargs={"literal_binds": True})
    plan = connection.execute(text(f"EXPLAIN ANALYZE {sql}")).scalars().all()
    print(f"==={title}===")
    for row in plan:
        print(row)


try:
    with engine.begin() as connection:
        IndexBase.metadata.create_all(
            connection,
            tables=[
                IndexedReadingNote.__table__,
                IndexedReadingNoteNotBookId.__table__,
            ],
        )

        rows = [
            {
                "book_id": 1 if number < 9_900 else 2,
                "content": f"测试笔记-{number}",
            }
            for number in range(10_000)
        ]

        connection.execute(insert(IndexedReadingNote), rows)
        connection.execute(insert(IndexedReadingNoteNotBookId), rows)

        connection.execute(text("ANALYZE indexed_reading_notes"))
        connection.execute(text("ANALYZE indexed_reading_notes_not_book_id"))

        statement = select(IndexedReadingNote).where(IndexedReadingNote.book_id == 1)
        explain(connection, "有 book_id 索引，book_id = 1", statement)

        statement = select(IndexedReadingNote).where(IndexedReadingNote.book_id == 2)
        explain(connection, "有 book_id 索引，book_id = 2", statement)

        statement = select(IndexedReadingNoteNotBookId).where(
            IndexedReadingNoteNotBookId.book_id == 1
        )
        explain(connection, "无 book_id 索引，book_id = 1", statement)

        statement = select(IndexedReadingNoteNotBookId).where(
            IndexedReadingNoteNotBookId.book_id == 2
        )
        explain(connection, "无 book_id 索引，book_id = 2", statement)

finally:
    engine.dispose()
