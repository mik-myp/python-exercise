"""Pydantic 书架练习 08：把评分更新合并到内存记录。

对应笔记：../笔记/08-合并评分更新.md
"""

from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class RatingUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)


class EntryStored(BaseModel):
    entry_id: str
    status: Literal["want", "reading", "finished"]
    rating: int | None = Field(ge=1, le=5)


if __name__ == "__main__":
    existing = {"entry_id": "entry-1", "status": "reading", "rating": 4}

    for item in ({}, {"rating": None}, {"rating": 5}):
        change = RatingUpdate.model_validate(item).model_dump(exclude_unset=True)
        candidate = existing.copy()
        candidate.update(change)

        print("原数据：", existing)
        print("提交字段：", change)
        print("候选数据：", candidate)
        print("重新校验：", EntryStored.model_validate(candidate).model_dump())

    # 1. 补丁校验阶段失败
    try:
        RatingUpdate(rating=6)
    except ValidationError as exc:
        print("补丁校验失败，原数据未变：", existing, [(e["loc"], e["type"]) for e in exc.errors()])

    # 2. 补丁合法，但合并后在完整模型校验阶段失败（验证 .copy() 隔离保护原字典）
    dirty_existing = {"entry_id": "entry-1", "status": "invalid-status", "rating": 4}
    try:
        patch = RatingUpdate(rating=None).model_dump(exclude_unset=True)
        dirty_candidate = dirty_existing.copy()
        dirty_candidate.update(patch)
        EntryStored.model_validate(dirty_candidate)
    except ValidationError as exc:
        print(
            "完整校验失败，原字典 rating 仍为 4：",
            dirty_existing,
            [(e["loc"], e["type"]) for e in exc.errors()],
        )
