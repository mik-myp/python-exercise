"""Pydantic 书架练习 02：为可空评分增加范围限制。

对应笔记：../笔记/02-字段范围约束.md
"""

from pydantic import BaseModel, Field, ValidationError


class BookshelfEntryCreate(BaseModel):
    book_id: str
    status: str = "want"
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：观察省略、None、边界内值与边界外值的行为。
    print(BookshelfEntryCreate(book_id="book-1").model_dump())
    print(BookshelfEntryCreate(book_id="book-2", rating=None).model_dump())

    print(BookshelfEntryCreate(book_id="book-3", rating=1).model_dump())
    print(BookshelfEntryCreate(book_id="book-4", rating=5).model_dump())

    try:
        print(BookshelfEntryCreate(book_id="book-5", rating=0).model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        print(BookshelfEntryCreate(book_id="book-6", rating=6).model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
