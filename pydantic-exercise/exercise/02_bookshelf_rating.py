"""Pydantic 书架新题 02：为可空评分增加范围限制。

讲解和题目见 ../笔记/02-字段范围约束.md。
模型与观察代码由学习者填写；上一题作答留在 01_bookshelf_create.py。
"""

from pydantic import BaseModel, Field, ValidationError


# 任务 1：沿用上一题的 BookshelfEntryCreate，为 rating 添加范围约束。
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
