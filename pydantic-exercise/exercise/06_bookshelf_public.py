"""Pydantic 书架新题 06：书目和标签的嵌套输出。

讲解和题目见 ../笔记/06-书架嵌套输出.md。
模型与观察代码由学习者填写；不包含参考答案。
"""

from pydantic import BaseModel, Field, StringConstraints, ValidationError
from typing import Annotated, Literal


# 任务 1：按题意定义 BookPublic、TagPublic、BookshelfEntryPublic。
# 可按需添加导入；rating 在本题中是可空但必填的字段。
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
    # 任务 2：从嵌套字典创建记录，观察类型和序列化，再分别观察两个无效输入。
    book1 = BookshelfEntryPublic(
        entry_id="book-1",
        book={"title": " 书名 1 ", "author": " 作者 1 "},
        status="reading",
        rating=None,
        tags=[{"id": "tag-1", "name": " 标签 1 "}, {"id": "tag-2", "name": "标签 2"}],
    )
    print(type(book1.book), type(book1.tags[0]), book1.model_dump())

    book2 = BookshelfEntryPublic(
        entry_id="book-2",
        book={"title": " 书名 2 ", "author": " 作者 2 "},
        status="reading",
        rating=None,
        tags=[],
    )
    print("空标签记录：", book2.model_dump())

    try:
        print(
            BookshelfEntryPublic(
                entry_id="book-3",
                book={"title": " 书名 3 "},
                status="reading",
                rating=None,
                tags=[],
            ).model_dump()
        )
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        print(
            BookshelfEntryPublic(
                entry_id="book-4",
                book={"title": " 书名 4 ", "author": " 作者 4 "},
                status="reading",
                rating=None,
                tags=[
                    {"id": "tag-1", "name": " 标签 1 "},
                    {"id": "tag-2", "name": "   "},
                ],
            ).model_dump()
        )
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
