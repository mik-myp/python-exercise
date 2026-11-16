"""Pydantic 书架新题 08：把评分更新合并到内存记录。

讲解、固定输入和期望行为见 ../笔记/08-合并评分更新.md。
模型和合并逻辑由学习者填写；不包含参考答案。
"""

from typing import Literal

from pydantic import BaseModel, Field, ValidationError


# 任务 1：定义 RatingUpdate 和 EntryStored，可按需添加导入。
class RatingUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)


class EntryStored(BaseModel):
    entry_id: str
    status: Literal["want", "reading", "finished"]
    rating: int | None = Field(ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：分别从相同旧记录出发，合并三个有效输入，观察结果和原记录。
    # 任务 3：观察超出范围的评分，并确认旧记录没有变化。

    existing = {"entry_id": "entry-1", "status": "reading", "rating": 4}

    for item in ({}, {"rating": None}, {"rating": 5}):
        change = RatingUpdate.model_validate(item).model_dump(exclude_unset=True)
        candidate = existing.copy()
        candidate.update(change)

        print("原数据：", existing)
        print("提交字段：", change)
        print("候选数据：", candidate)
        print("重新校验：", EntryStored.model_validate(candidate).model_dump())

    try:
        error_change = RatingUpdate(rating=6).model_dump(exclude_unset=True)
        error_candidate = existing.copy()
        error_candidate.update(error_change)
    except ValidationError as exc:
        print(existing)
        print([(error["loc"], error["type"]) for error in exc.errors()])
