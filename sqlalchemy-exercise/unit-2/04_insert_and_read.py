from sqlalchemy import select

from db import SessionLocal, engine
from intro_models import BaseNote


def main() -> None:
    try:
        with SessionLocal() as session:
            note = BaseNote(
                book_title="SQLAlchemy 阶段 2",
                content="第一条 ORM 插入记录",
            )
            session.add(note)
            session.commit()
            print("提交后的 id：", note.id)

        with SessionLocal() as session:
            statement = select(BaseNote).order_by(BaseNote.id.desc())
            notes = session.scalars(statement).all()

            for note in notes:
                print(note.id, note.book_title, note.content)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
