"""Pydantic 书架练习 03：限制阅读状态的允许值。

对应笔记：../笔记/03-限定阅读状态.md
"""

from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class BookshelfEntryCreate(BaseModel):
    book_id: str
    status: Literal["want", "reading", "finished"] = "want"
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：观察默认值、全部允许值以及两个无效输入。

    print(BookshelfEntryCreate(book_id="book-1").model_dump())
    print(BookshelfEntryCreate(book_id="book-2", status="finished").model_dump())
    print(BookshelfEntryCreate(book_id="book-3", status="reading").model_dump())
    print(BookshelfEntryCreate(book_id="book-4", status="want").model_dump())

    try:
        print(BookshelfEntryCreate(book_id="book-5", status="finish").model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        print(BookshelfEntryCreate(book_id="book-6", status=None).model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
