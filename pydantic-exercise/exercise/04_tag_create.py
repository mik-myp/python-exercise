"""Pydantic 书架新题 04：清理并限制个人标签名。

讲解和题目见 ../笔记/04-字符串清理与长度.md。
模型与观察代码由学习者填写；之前的书架模型作答保持原样。
"""

from pydantic import BaseModel, StringConstraints, ValidationError
from typing import Annotated


# 任务 1：添加必要导入，定义 TagCreate 并约束 name。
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
