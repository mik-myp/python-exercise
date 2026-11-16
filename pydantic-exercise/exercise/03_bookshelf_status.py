"""Pydantic 书架新题 03：限制阅读状态的允许值。

讲解和题目见 ../笔记/03-限定阅读状态.md。
模型与观察代码由学习者填写；上一题作答留在 02_bookshelf_rating.py。
"""

from pydantic import BaseModel, Field, ValidationError
from typing import Literal


# 任务 1：沿用上一题模型，添加必要导入，并限定 status 的允许值。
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
