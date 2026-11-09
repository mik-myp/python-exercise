from sqlalchemy import Integer, String, create_engine, delete, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///diagnose-Q3.db", echo=True)


class Base(DeclarativeBase):
    pass


class Reader(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    score: Mapped[int] = mapped_column(Integer, default=0)

    def __repr__(self) -> str:
        return f"Reader(id={self.id!r}, name={self.name!r}, score={self.score!r})"


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(Reader.__table__))


with Session(engine) as session, session.begin():
    session.add_all(
        [
            Reader(name="小明", score=80),
            Reader(name="小红", score=80),
            Reader(name="小华", score=90),
        ]
    )


with Session(engine) as session, session.begin():
    result1 = session.scalars(
        select(Reader).order_by(Reader.score.desc(), Reader.id).limit(1)
    ).first()

    result2 = session.scalars(select(Reader.name)).all()

    result3 = session.scalar(select(func.count()).select_from(Reader))

    result4 = session.execute(
        select(Reader.score, func.count(Reader.id)).group_by(Reader.score)
    ).all()

    print("题目 1：", type(result1).__name__, result1)
    print("题目 2：", type(result2).__name__, result2)
    print("题目 3：", type(result3).__name__, result3)
    print("题目 4：", type(result4).__name__, result4)
