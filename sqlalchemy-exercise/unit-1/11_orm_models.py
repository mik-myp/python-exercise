from sqlalchemy import String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

engine = create_engine("sqlite:///unit11.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    nickname: Mapped[str | None] = mapped_column(String(50))

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, name={self.name!r}, nickname={self.nickname!r})"


print("已登记的表：", list(Base.metadata.tables))
print("User 的底层表：", User.__table__)
print("列名：", list(User.__table__.c.keys()))
print("name 允许 NULL：", User.__table__.c.name.nullable)
print("nickname 允许 NULL：", User.__table__.c.nickname.nullable)


"""
Base.metadata.create_all(engine) 生成的建表 SQL（表不存在时）：

CREATE TABLE users (
    id INTEGER NOT NULL,
    name VARCHAR(50) NOT NULL,
    nickname VARCHAR(50),
    PRIMARY KEY (id),
    UNIQUE (name)
)
"""
Base.metadata.create_all(engine)


user = User(name="小明", nickname=None)

print("实例类型：", type(user).__name__)
print("实例属性：", user.name, user.nickname)
print("尚未分配的主键：", user.id)
print("实例：", user)
