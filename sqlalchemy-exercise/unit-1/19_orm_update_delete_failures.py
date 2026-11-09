from sqlalchemy import String, create_engine, delete, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///unit19.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    score: Mapped[int]

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, name={self.name!r}, score={self.score!r})"


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(User.__table__))

with Session(engine) as session, session.begin():
    session.add_all(
        [
            User(name="小明", score=80),
            User(name="小红", score=90),
        ]
    )


with Session(engine) as session, session.begin():
    user = session.get(User, 1)
    print("修改前：", user)

    """
    事务结束前 flush 产生的 sql 语句：

    UPDATE users
    SET score = 85
    WHERE users.id = 1
    """

    user.score = 85

    print("修改后：", user)
    print("待保存的修改对象：", list(session.dirty))

with Session(engine) as session:
    user = session.get(User, 1)
    print("新 Session 读取：", user)


with Session(engine) as session, session.begin():
    user = session.get(User, 2)
    print("准备删除：", user)

    """
    flush 产生的 sql 语句：

    DELETE FROM users
    WHERE users.id = 2
    """

    session.delete(user)
    print("待删除对象：", list(session.deleted))

    session.flush()
    print("flush 后 deleted 状态：", inspect(user).deleted)


print("提交后 detached 状态：", inspect(user).detached)


with Session(engine) as session:
    deleted_user = session.get(User, 2)

print("新 Session 查询已删除用户：", deleted_user)


with Session(engine) as session:
    duplicate = User(name="小明", score=100)
    session.add(duplicate)

    """
    flush 产生的 sql 语句：

    INSERT INTO users (name, score)
    VALUES ('小明', 100)
    """

    try:
        session.flush()
    except IntegrityError as error:
        print("唯一约束失败：", type(error.orig).__name__)
        print("失败后 Pending：", inspect(duplicate).pending)

        try:
            session.execute(select(User.id))
        except Exception as blocked_error:
            print("未回滚继续使用：", type(blocked_error).__name__)

        session.rollback()

        print("回滚后 transient：", inspect(duplicate).transient)
        print("回滚后对象仍在 Session：", duplicate in session)

        restored_user = session.get(User, 1)
        print("回滚后读取：", restored_user)
