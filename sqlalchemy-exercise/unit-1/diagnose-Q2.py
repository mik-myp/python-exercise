from sqlalchemy import String, create_engine, delete, func, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///diagnose-Q2.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)


Base.metadata.create_all(engine)


def exists_in_another_connection(name: str) -> bool:
    with engine.connect() as connection:
        return (
            connection.execute(
                text("SELECT EXISTS(SELECT 1 FROM users WHERE name = :name)"),
                {"name": name},
            ).scalar_one()
            == 1
        )


with engine.begin() as connection:
    connection.execute(delete(User.__table__))

with Session(engine) as session:
    user = User(name="zhangsan")
    print(
        "创建后",
        {
            "transient": inspect(user).transient,
            "pending": inspect(user).pending,
            "persistent": inspect(user).persistent,
            "detached": inspect(user).detached,
            "主键": user.id,
            "user in session": user in session,
            "其他连接能读到：": exists_in_another_connection("zhangsan"),
        },
    )
    session.add(user)
    print(
        "add() 后",
        {
            "transient": inspect(user).transient,
            "pending": inspect(user).pending,
            "persistent": inspect(user).persistent,
            "detached": inspect(user).detached,
            "主键": user.id,
            "user in session": user in session,
            "其他连接能读到：": exists_in_another_connection("zhangsan"),
        },
    )
    session.flush()
    print(
        "flush() 后",
        {
            "transient": inspect(user).transient,
            "pending": inspect(user).pending,
            "persistent": inspect(user).persistent,
            "detached": inspect(user).detached,
            "主键": user.id,
            "user in session": user in session,
            "其他连接能读到：": exists_in_another_connection("zhangsan"),
        },
    )
    session.commit()
    print(
        "commit() 后",
        {
            "transient": inspect(user).transient,
            "pending": inspect(user).pending,
            "persistent": inspect(user).persistent,
            "detached": inspect(user).detached,
            "主键": user.id,
            "user in session": user in session,
            "其他连接能读到：": exists_in_another_connection("zhangsan"),
        },
    )

with Session(engine) as session:
    user = User(name="lisi")
    session.add(user)


with Session(engine) as session:
    user = User(name="wangwu")
    session.add(user)
    session.flush()
    session.rollback()


with Session(engine) as session:
    for name in ("lisi", "wangwu"):
        exists = session.scalar(select(func.count(User.id)).where(User.name == name))
        print(name, "数据库是否存在：", exists == 1)
