from datetime import datetime

from sqlalchemy import (
    DateTime,
    String,
    create_engine,
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

engine = create_engine("sqlite:///unit12.db", echo=True)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    status: Mapped[str] = mapped_column(String(50), default="want")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
    )


Base.metadata.create_all(engine)

delete_statement = delete(User.__table__)
insert_statement = insert(User.__table__)

with engine.begin() as connection:
    connection.execute(delete_statement)
    connection.execute(insert_statement, {"name": "小明"})

"""
statement 对应的 sql 语句：

SELECT 
  users.name, 
  users.status, 
  users.created_at, 
  users.updated_at 
FROM users 
"""
statement = select(
    User.__table__.c.name,
    User.__table__.c.status,
    User.__table__.c.created_at,
    User.__table__.c.updated_at,
)


with engine.connect() as connection:
    row = connection.execute(statement).one()

print("默认插入结果：", row)


"""
statement 对应的 sql 语句（onupdate 会自动补入 updated_at）：

UPDATE users 
SET status = 'reading', updated_at = :updated_at
WHERE users.name = '小明'
"""
statement = (
    update(User.__table__)
    .where(User.__table__.c.name == "小明")
    .values(status="reading")
)

with engine.begin() as connection:
    connection.execute(statement)

"""
statement 对应的 sql 语句：

SELECT 
  users.status, 
  users.created_at, 
  users.updated_at 
FROM users 
"""
statement = select(
    User.__table__.c.status,
    User.__table__.c.created_at,
    User.__table__.c.updated_at,
)

with engine.connect() as connection:
    row = connection.execute(statement).one()

print("更新后的时间：", row)
