"""Pydantic 书架新题 07：区分评分未提交与显式清空。

讲解和具体输入见 ../笔记/07-区分未提交与空值.md。
模型和观察代码由学习者填写；不包含参考答案。
"""

from pydantic import BaseModel, Field, ValidationError


# 任务 1：定义 RatingUpdate，按题意声明评分字段。
class RatingUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：观察三个有效输入的两种序列化结果，以及一个超范围输入。
    omitted = RatingUpdate()
    cleared = RatingUpdate(rating=None)
    changed = RatingUpdate(rating=4)

    for item in (omitted, cleared, changed):
        print(item.model_dump())
        print(item.model_dump(exclude_unset=True))

    try:
        RatingUpdate(rating=6).model_dump()
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
