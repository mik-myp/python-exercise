from sqlalchemy import Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class IndexBase(DeclarativeBase):
    pass


class IndexedReadingNote(IndexBase):
    __tablename__ = "indexed_reading_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)

    __table_args__ = (
        Index(
            "idx_indexed_reading_notes_book_id",
            "book_id",
        ),
    )


class IndexedReadingNoteNotBookId(IndexBase):
    __tablename__ = "indexed_reading_notes_not_book_id"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
