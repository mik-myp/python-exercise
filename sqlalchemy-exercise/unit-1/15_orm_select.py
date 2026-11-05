from sqlalchemy import String, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///unit15.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    score: Mapped[int] = mapped_column(default=0)

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, name={self.name!r}, score={self.score!r})"


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(User.__table__))

with Session(engine) as session, session.begin():
    session.add_all(
        [
            User(name="小明", score=80),
            User(name="小红", score=95),
            User(name="小华", score=90),
        ]
    )


"""
statement 对应的 sql 语句：

SELECT 
  users.id, 
  users.name, 
  users.score 
FROM users 
ORDER BY users.id
"""
statement = select(User).order_by(User.id)

with Session(engine) as session:
    users = session.scalars(statement).all()

print("全部用户：", users)


"""
statement 对应的 sql 语句：

SELECT 
  users.id, 
  users.name, 
  users.score 
FROM users 
WHERE users.score >= 85
ORDER BY users.score DESC, users.id
LIMIT 1 OFFSET 1
"""
statement = (
    select(User)
    .where(User.score >= 85)
    .order_by(User.score.desc(), User.id)
    .limit(1)
    .offset(1)
)

with Session(engine) as session:
    user = session.scalars(statement).one_or_none()

print("分页后的用户：", user)


"""
statement 对应的 sql 语句：

SELECT 
  users.name, 
  users.score 
FROM users 
WHERE users.score >= 85
ORDER BY users.score DESC, users.id
"""
statement = (
    select(User.name, User.score)
    .where(User.score >= 85)
    .order_by(User.score.desc(), User.id)
)

with Session(engine) as session:
    rows = session.execute(statement).all()

print("多列结果：", rows)


"""
statement 对应的 sql 语句：

SELECT 
  users.name 
FROM users 
ORDER BY users.id
"""
statement = select(User.name).order_by(User.id)

with Session(engine) as session:
    names = session.scalars(statement).all()

print("名称列表：", names)
