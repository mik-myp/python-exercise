from sqlalchemy.exc import IntegrityError

from db import SessionLocal, engine
from constraint_models import ConstraintBase, RatingNote


def main() -> None:
    try:
        ConstraintBase.metadata.create_all(engine, tables=[RatingNote.__table__])

        with SessionLocal() as session:
            note = RatingNote(
                book_title="非法评分测试",
                content="用于观察评分范围约束",
                rating=999,
            )
            session.add(note)
            session.commit()
            print("插入成功：", note.id)
    except IntegrityError as error:
        session.rollback()
        print("插入失败：", error.orig)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
