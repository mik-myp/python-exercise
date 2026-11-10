from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class RelationshipBase(DeclarativeBase):
    pass


class Book(RelationshipBase):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    notes: Mapped[list["ReadingNote"]] = relationship(back_populates="book")


class ReadingNote(RelationshipBase):
    __tablename__ = "reading_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    rating: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        insert_default=func.now(),
    )
    source_url: Mapped[str | None] = mapped_column(String(500))
    book: Mapped[Book] = relationship(back_populates="notes")

    __table_args__ = (
        CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_reading_notes_rating_range",
        ),
        UniqueConstraint(
            "source_url",
            name="uq_reading_notes_source_url",
        ),
    )
