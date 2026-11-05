from sqlalchemy import String, create_engine, delete, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///unit16.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    team: Mapped[str] = mapped_column(String(50))
    score: Mapped[int | None]


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(User.__table__))

"""
user_count_statement 对应的 sql 语句：

SELECT 
  count(*) AS user_count
FROM users
"""
user_count_statement = select(func.count().label("user_count")).select_from(User)

"""
score_count_statement 对应的 sql 语句：

SELECT 
  count(users.score) AS score_count
FROM users
"""
score_count_statement = select(func.count(User.score).label("score_count"))

"""
names_statement 对应的 sql 语句：

SELECT 
  users.name 
FROM users 
ORDER BY users.id
"""
names_statement = select(User.name).order_by(User.id)

with Session(engine) as session, session.begin():
    session.add_all(
        [
            User(name="小明", team="A", score=80),
            User(name="小红", team="A", score=90),
            User(name="小华", team="B", score=95),
            User(name="未评分", team="B", score=None),
        ]
    )


with Session(engine) as session:
    user_count = session.scalar(user_count_statement)

    score_count = session.scalar(score_count_statement)

    names = session.scalars(names_statement).all()

print("用户总数：", user_count)
print("非 NULL 评分数：", score_count)
print("名称列表：", names)


"""
statement 对应的 sql 语句：

SELECT 
  count(*) AS user_count, 
  count(users.score) AS score_count 
FROM users
"""
statement = select(
    func.count().label("user_count"),
    func.count(User.score).label("score_count"),
)

with Session(engine) as session:
    row = session.execute(statement).one()


print("多列统计：", row)
print("按标签读取：", row.user_count, row.score_count)


statement = (
    select(
        User.team,
        func.count().label("member_count"),
        func.count(User.score).label("score_count"),
        func.avg(User.score).label("average_score"),
    )
    .group_by(User.team)
    .order_by(User.team)
)

"""
statement 对应的 sql 语句：

SELECT 
  users.team, 
  count(*) AS member_count, 
  count(users.score) AS score_count, 
  avg(users.score) AS average_score 
FROM users 
GROUP BY users.team
ORDER BY users.team
"""

with Session(engine) as session:
    rows = session.execute(statement).all()


print("按团队统计：", rows)
