"""Pydantic 书架新题 10：状态可省略但不能显式为空。

讲解、字段约定和固定输入见 ../笔记/10-状态可省略但不接受空值.md。
模型和观察代码由学习者填写；不包含参考答案。
"""

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from typing import Literal


# 任务 1：定义 BookshelfEntryUpdate；按需添加导入和字段校验器。
class BookshelfEntryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["want", "reading", "finished"] | None = None
    rating: int | None = Field(default=None, ge=1, le=5)

    @field_validator("status", mode="before")
    @classmethod
    def reject_none(cls, value):
        if value is None:
            raise ValueError("status 不能为 None")
        return value


if __name__ == "__main__":
    # 任务 2：逐个观察笔记中的有效输入及无效输入。
    for data in (
        {},
        {"status": "reading"},
        {"status": None},
        {"status": "unknown"},
        {"rating": None},
        {"rating": 5},
        {"ratng": 5},
    ):
        try:
            item = BookshelfEntryUpdate.model_validate(data).model_dump(
                exclude_unset=True
            )
            print(data, "=>", item)
        except ValidationError as exc:
            print(data, "=>", [(error["loc"], error["type"]) for error in exc.errors()])
