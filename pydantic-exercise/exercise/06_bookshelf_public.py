"""Pydantic 书架练习 06：书目和标签的嵌套输出。

对应笔记：../笔记/06-书架嵌套输出.md
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, ValidationError


class BookPublic(BaseModel):
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    author: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]


class TagPublic(BaseModel):
    id: str
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]


class BookshelfEntryPublic(BaseModel):
    entry_id: str
    book: BookPublic
    status: Literal["want", "reading", "finished"]
    rating: Annotated[int | None, Field(ge=1, le=5)]
    tags: list[TagPublic]


if __name__ == "__main__":
    entry1 = BookshelfEntryPublic.model_validate(
        {
            "entry_id": "entry-1",
            "book": {"title": " 书名 1 ", "author": " 作者 1 "},
            "status": "reading",
            "rating": None,
            "tags": [{"id": "tag-1", "name": " 标签 1 "}, {"id": "tag-2", "name": "标签 2"}],
        }
    )
    dumped = entry1.model_dump()
    print("dump 后：", dumped)
    print("dump 后嵌套属性类型仍为模型：", type(entry1.book).__name__, type(entry1.tags[0]).__name__)

    entry2 = BookshelfEntryPublic.model_validate(
        {
            "entry_id": "entry-2",
            "book": {"title": " 书名 2 ", "author": " 作者 2 "},
            "status": "reading",
            "rating": None,
            "tags": [],
        }
    )
    print("空标签记录：", entry2.model_dump())

    try:
        BookshelfEntryPublic.model_validate(
            {
                "entry_id": "entry-3",
                "book": {"title": " 书名 3 "},
                "status": "reading",
                "rating": None,
                "tags": [],
            }
        )
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        BookshelfEntryPublic.model_validate(
            {
                "entry_id": "entry-4",
                "book": {"title": " 书名 4 ", "author": " 作者 4 "},
                "status": "reading",
                "rating": None,
                "tags": [
                    {"id": "tag-1", "name": " 标签 1 "},
                    {"id": "tag-2", "name": "   "},
                ],
            }
        )
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
