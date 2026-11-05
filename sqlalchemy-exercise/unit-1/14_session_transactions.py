from sqlalchemy import String, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///unit14.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(User.__table__))

"""
未提交对象 flush 产生的 sql 语句：

INSERT INTO users (name)
VALUES ('未提交')
"""

with Session(engine) as session:
    session.add(User(name="未提交"))
    session.flush()
    print("flush 后，对象主键已生成")

with Session(engine) as session:
    user = session.scalars(
        select(User).where(User.name == "未提交"),
    ).one_or_none()

print("未提交关闭后的查询", user)


"""
显式提交对象产生的 sql 语句：

INSERT INTO users (name)
VALUES ('显式提交')
"""

with Session(engine) as session:
    session.add(User(name="显式提交"))
    session.commit()

"""
主动回滚对象 flush 产生的 sql 语句：

INSERT INTO users (name)
VALUES ('主动回滚')
"""

with Session(engine) as session:
    session.add(User(name="主动回滚"))
    session.flush()
    session.rollback()

with Session(engine) as session:
    committed = session.scalars(
        select(User).where(User.name == "显式提交")
    ).one_or_none()
    rolled_back = session.scalars(
        select(User).where(User.name == "主动回滚")
    ).one_or_none()

print("显式提交查询：", committed)
print("主动回滚查询：", rolled_back)


with Session(engine) as session, session.begin():
    session.add(User(name="begin 自动提交"))

try:
    with Session(engine) as session, session.begin():
        session.add(User(name="整组回滚"))
        session.flush()
        session.add(User(name="begin 自动提交"))
        session.flush()
except IntegrityError as error:
    print("第二个对象冲突，整组回滚：", type(error.orig).__name__)


with Session(engine) as session:
    auto_commit = session.scalars(
        select(User).where(User.name == "begin 自动提交")
    ).one_or_none()
    rolled_back = session.scalars(
        select(User).where(User.name == "整组回滚")
    ).one_or_none()

print("begin 自动提交查询：", auto_commit)
print("异常整组回滚查询：", rolled_back)
