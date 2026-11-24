"""Pydantic 书架练习 12：MISSING 与状态字段的接口描述。

对应笔记：../笔记/12-未提供标记与接口描述.md
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, MISSING, ValidationError


class BookshelfEntryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["want", "reading", "finished"] | MISSING = MISSING
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    for item in (
        {},
        {"status": "reading"},
        {"status": None},
        {"status": "unknown"},
        {"rating": None},
        {"rating": 5},
        {"rating": 6},
        {"ratng": 5},
    ):
        try:
            print(
                item,
                "=>",
                BookshelfEntryUpdate.model_validate(item).model_dump(exclude_unset=True),
            )
        except ValidationError as exc:
            print(item, "=>", [(error["loc"], error["type"]) for error in exc.errors()])

    schema = BookshelfEntryUpdate.model_json_schema()
    print("status schema:", schema["properties"]["status"])
    print("required:", schema.get("required", []))
