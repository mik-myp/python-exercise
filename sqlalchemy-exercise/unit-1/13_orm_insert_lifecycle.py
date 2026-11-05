from sqlalchemy import String, create_engine, delete, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///unit13.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(50), unique=True)

    def __repr__(self):
        return f"User(id={self.id!r}, name={self.name!r})"


Base.metadata.create_all(engine)


with engine.begin() as connection:
    connection.execute(delete(User.__table__))

"""
flush 产生的 sql 语句：

INSERT INTO users (name)
VALUES ('小明')
"""

user = User(name="小明")
state = inspect(user)

print("创建后：", user)
print("transient：", state.transient)
print("pending：", state.pending)
print("persistent：", state.persistent)

with Session(engine) as session:
    session.add(user)
    state = inspect(user)

    print("add 后：", user)
    print("transient：", state.transient)
    print("pending：", state.pending)
    print("persistent：", state.persistent)

    session.flush()
    state = inspect(user)

    print("flush 后：", user)
    print("pending：", state.pending)
    print("persistent：", state.persistent)
    print("Session 中的对象：", list(session))

    session.commit()
    print("commit 后：", user)

state = inspect(user)
print("Session 关闭后：", user)
print("persistent：", state.persistent)
print("detached：", state.detached)


"""
session.get(User, 1) 对应的 sql 语句：

SELECT 
  users.id, 
  users.name 
FROM users 
WHERE users.id = 1
"""

with Session(engine) as session:
    loaded_user = session.get(User, 1)
    state = inspect(loaded_user)

    print("新 Session 读取：", loaded_user)
    print("persistent：", state.persistent)
    print("与旧实例是同一个 Python 对象：", loaded_user is user)
