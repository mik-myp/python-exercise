"""Pydantic 书架练习 10：状态可省略但不能显式为空。

对应笔记：../笔记/10-状态可省略但不接受空值.md
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class BookshelfEntryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["want", "reading", "finished"] | None = None
    rating: int | None = Field(default=None, ge=1, le=5)

    @field_validator("status", mode="before")
    @classmethod
    def reject_none(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("status 不能为 None")
        return value


if __name__ == "__main__":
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
