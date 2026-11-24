"""Pydantic 书架练习 05：区分用户创建输入和公开输出。

对应笔记：../笔记/05-用户输入与公开输出.md
"""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ValidationError


class UserCreate(BaseModel):
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=50,
        ),
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserPublic(BaseModel):
    id: str
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=50,
        ),
    ]


if __name__ == "__main__":
    # 任务 2：创建输入与公开模型，观察字段；分别处理两个无效输入。
    login_user = UserCreate(username=" reader ", password="example-password")
    user = UserPublic(id="user-1", username=login_user.username)

    print("输入模型：", login_user.model_dump())
    print("公开模型：", user.model_dump())

    try:
        print(UserCreate(username="  ", password="example-password").model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])

    try:
        print(UserCreate(username=" user1 ", password="12345").model_dump())
    except ValidationError as exc:
        print([(error["loc"], error["type"]) for error in exc.errors()])
