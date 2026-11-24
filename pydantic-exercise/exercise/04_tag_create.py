"""Pydantic 书架练习 04：清理并限制个人标签名。

对应笔记：../笔记/04-字符串清理与长度.md
"""

from typing import Annotated

from pydantic import BaseModel, StringConstraints, ValidationError


class TagCreate(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=50,
        ),
    ]


if __name__ == "__main__":
    # 任务 2：观察空白清理、纯空白、长度上限及超出上限的输入。
    for value in (" Python 学习 ", " ", "x" * 50, "x" * 51):
        try:
            print(TagCreate(name=value).model_dump())
        except ValidationError as exc:
            print([(error["loc"], error["type"]) for error in exc.errors()])
