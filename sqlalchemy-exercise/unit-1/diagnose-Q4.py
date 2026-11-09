from sqlalchemy import (
    ForeignKey,
    Integer,
    String,
    create_engine,
    delete,
    event,
    func,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
)

engine = create_engine("sqlite:///diagnose-Q4.db", echo=True)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    autocommit = dbapi_connection.autocommit
    dbapi_connection.autocommit = True

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

    dbapi_connection.autocommit = autocommit


class Base(DeclarativeBase):
    pass


class Reader(Base):
    __tablename__ = "readers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[list["Note"]] = relationship(back_populates="reader")

    def __repr__(self) -> str:
        return f"Reader(id={self.id!r}, name={self.name!r}, score={self.score!r})"


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    reader_id: Mapped[int] = mapped_column(ForeignKey("readers.id"))
    reader: Mapped[Reader] = relationship(back_populates="notes")


Base.metadata.create_all(engine)

with engine.begin() as connection:
    connection.execute(delete(Note.__table__))
    connection.execute(delete(Reader.__table__))


reader = Reader(name="小明")
python_note = Note(title="Python 入门")
sql_note = Note(title="SQL 入门")
reader.notes.append(python_note)
reader.notes.append(sql_note)

print("读者的笔记：", [item.title for item in reader.notes])
print("笔记的读者：", sql_note.reader.name, python_note.reader.name)


with Session(engine) as session, session.begin():
    session.add(reader)


with engine.connect() as connection:
    result = connection.execute(select(Note)).all()

    print("数据库中所有的笔记：", result)

with Session(engine) as session:
    loader_reader = session.get(Reader, 1)

    note_titles = [note.title for note in loader_reader.notes]

    print("新 Session 中读者的笔记：", note_titles)

    loaded_book = session.get(Note, 1)

    print("新 Session 中笔记的读者：", loaded_book.reader.name)


invalid_note = Note(title="不存在的读者笔记", reader_id=999)

with Session(engine) as session:
    try:
        session.add(invalid_note)
        session.flush()
    except IntegrityError as error:
        print("无效读者被拒绝：", type(error.orig).__name__)
        session.rollback()
