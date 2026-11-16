"""Pydantic 书架新题 09：拒绝评分更新中的额外输入。

讲解、固定输入和期望行为见 ../笔记/09-拒绝额外输入.md。
模型和观察代码由学习者填写；不包含参考答案。
"""

from pydantic import BaseModel, ConfigDict, Field, ValidationError


# 任务 1：定义 RatingUpdate，并配置额外输入规则。
class RatingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：逐个观察三个有效输入和两个无效输入。
    print(RatingUpdate.model_validate({}).model_dump(exclude_unset=True))
    print(RatingUpdate.model_validate({"rating": None}).model_dump(exclude_unset=True))
    print(RatingUpdate.model_validate({"rating": 4}).model_dump(exclude_unset=True))
    try:
        print(RatingUpdate.model_validate({"ratng": 4}).model_dump(exclude_unset=True))
    except ValidationError as exc:
        print("禁止：", [(error["loc"], error["type"]) for error in exc.errors()])

    try:
        print(
            RatingUpdate.model_validate(
                {"rating": 4, "user_id": "another-user"}
            ).model_dump(exclude_unset=True)
        )
    except ValidationError as exc:
        print("禁止：", [(error["loc"], error["type"]) for error in exc.errors()])
