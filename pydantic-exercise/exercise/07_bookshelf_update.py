"""Pydantic 书架练习 07：区分评分未提交与显式清空。

对应笔记：../笔记/07-区分未提交与空值.md
"""

from pydantic import BaseModel, Field, ValidationError


class RatingUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    for label, item in (
        ("省略", RatingUpdate()),
        ("显式清空", RatingUpdate(rating=None)),
        ("修改评分", RatingUpdate(rating=4)),
    ):
        print(
            label,
            "fields_set=",
            item.model_fields_set,
            "dump=",
            item.model_dump(),
            "exclude_unset=",
            item.model_dump(exclude_unset=True),
        )

    try:
        RatingUpdate(rating=6)
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
