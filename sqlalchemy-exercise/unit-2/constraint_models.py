from datetime import datetime

from sqlalchemy import CheckConstraint, String, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class ConstraintBase(DeclarativeBase):
    pass


class RatingNote(ConstraintBase):
    __tablename__ = "rating_reading_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    rating: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        insert_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_rating_reading_notes_rating_range",
        ),
    )


class SourceNote(ConstraintBase):
    __tablename__ = "source_reading_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    rating: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        insert_default=func.now(),
    )
    source_url: Mapped[str | None] = mapped_column(String(500))

    __table_args__ = (
        CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_source_reading_notes_rating_range",
        ),
        UniqueConstraint(
            "source_url",
            name="uq_source_reading_notes_source_url",
        ),
    )
