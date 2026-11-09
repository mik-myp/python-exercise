from datetime import datetime

from sqlalchemy import DateTime, Integer, String, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///diagnose-Q1.db", echo=True)


class Base(DeclarativeBase):
    pass


class Reader(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nickname: Mapped[str | None] = mapped_column(String(50), nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False,
    )


print("建表前", Reader)

Base.metadata.create_all(engine)

print("建表后", Reader.__table__.c)

with Session(engine) as session:
    reader = Reader(name="zhangsan", nickname="zhangsannick")

    print("实例刚创建、未 add", reader.id, reader.score, reader.created_at)

    session.add(reader)

    print("add 后、flush 前", reader.id, reader.score, reader.created_at)

    session.flush()

    print("flush 后", reader.id, reader.score, reader.created_at)
