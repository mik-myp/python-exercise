from db import SessionLocal, engine
from relationship_models import Book, ReadingNote, RelationshipBase
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def try_insert_note(
    session: Session,
    *,
    book_id: int,
    content: str,
    rating: int,
) -> bool:
    """插入一条 ReadingNote；成功返回 True，违反约束返回 False。"""
    try:
        note = ReadingNote(
            book_id=book_id,
            content=content,
            rating=rating,
        )
        session.add(note)
        session.commit()
        return True

    except IntegrityError:
        session.rollback()
        return False


def main() -> None:
    try:
        RelationshipBase.metadata.create_all(
            engine, tables=[Book.__table__, ReadingNote.__table__]
        )

        with SessionLocal() as session:
            print("测试添加一本书")
            book = Book(title="约束综合测试")
            session.add(book)
            session.commit()

            print("测试添加一个笔记")
            try_insert_note(session, book_id=book.id, content="合法笔记", rating=5)

            print("测试添加一个非法评分的笔记")
            try_insert_note(
                session, book_id=book.id, content="非法评分测试", rating=999
            )

            print("测试添加一个不存在图书的笔记")
            try_insert_note(
                session, book_id=999999, content="不存在图书测试", rating=4
            )

            print("查询这本书的所有笔记")
            notes = session.scalars(
                select(ReadingNote)
                .where(ReadingNote.book_id == book.id)
                .order_by(ReadingNote.id.asc())
            ).all()

            print("书籍 ID：", book.id)
            print("合法笔记数量：", len(notes))

            for note in notes:
                print(
                    f"- 笔记 ID：{note.id}，内容：{note.content}，评分：{note.rating}"
                )

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
