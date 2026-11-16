"""Pydantic 书架新题 01：创建输入中的必填、默认值与可空字段。

题目和示例讲解在 ../笔记/01-必填默认值与可空.md；练习目标与书架项目一致。
本文件中的模型由学习者完成，不含参考答案。可以按需添加观察代码。
"""

from pydantic import BaseModel, ValidationError


# 任务 1：在此定义 BookshelfEntryCreate。
# 请根据笔记中的字段要求填写；不要把阅读状态放进独立的书目对象。
class BookshelfEntryCreate(BaseModel):
    book_id: str
    status: str = "want"
    rating: int | None = None


if __name__ == "__main__":
    # 任务 2：创建笔记中指定的两个有效实例，并观察模型字段和 model_dump()。
    # 任务 3：分别尝试遗漏 book_id、为 status 传入 None。
    #         有效情况输出结果；无效情况捕获 ValidationError，避免程序提前退出。
    book1 = BookshelfEntryCreate(book_id="book-1")
    print(book1.model_dump())

    book2 = BookshelfEntryCreate(book_id="book-2", status="finished", rating=5)
    print(book2.model_dump())

    try:
        BookshelfEntryCreate(status="finish", rating=10)
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        BookshelfEntryCreate(book_id="book-3", status=None)
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
