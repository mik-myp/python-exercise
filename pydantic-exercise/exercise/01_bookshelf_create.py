"""Pydantic 书架练习 01：创建输入中的必填、默认值与可空字段。

对应笔记：../笔记/01-必填默认值与可空.md
"""

from pydantic import BaseModel, ValidationError


class BookshelfEntryCreate(BaseModel):
    book_id: str
    status: str = "want"
    rating: int | None = None


if __name__ == "__main__":
    entry1 = BookshelfEntryCreate(book_id="book-1")
    print(entry1, entry1.model_dump())

    entry2 = BookshelfEntryCreate(book_id="book-2", status="finished", rating=5)
    print(entry2, entry2.model_dump())

    try:
        BookshelfEntryCreate()  # type: ignore[call-arg]
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        BookshelfEntryCreate(book_id="book-3", status=None)  # type: ignore[arg-type]
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
