from datetime import datetime, timezone

from sqlalchemy import DateTime, String, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 第一遍：只做编译对照，不创建 Engine、不连接任何数据库。
# 用方言对象直接编译，观察占位符、类型翻译和生成的 SQL。


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


print("SQLite 占位符风格：", sqlite.dialect().paramstyle)
print("PostgreSQL 占位符风格：", postgresql.dialect().paramstyle)

statement = select(User).where(User.name == "小明")

for dialect_name, dialect in {
    "SQLite": sqlite.dialect(),
    "PostgreSQL": postgresql.dialect(),
}.items():
    print(f"{dialect_name} 类型翻译：")
    print("  主键：", User.__table__.c.id.type.compile(dialect))
    print("  名称：", User.__table__.c.name.type.compile(dialect))
    print("  时间：", User.__table__.c.created_at.type.compile(dialect))
    print("  查询：", statement.compile(dialect=dialect))
