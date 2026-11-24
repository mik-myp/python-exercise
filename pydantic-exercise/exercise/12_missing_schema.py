"""Pydantic 书架新题 12：MISSING 与状态字段的接口描述。

讲解、版本前提、输入和预期行为见 ../笔记/12-未提供标记与接口描述.md。
模型及观察代码由学习者填写；不包含参考答案。
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, MISSING, ValidationError


# 任务 1：按题意定义 BookshelfEntryUpdate；按需补充导入。
class BookshelfEntryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["want", "reading", "finished"] | MISSING = MISSING
    rating: int | None = Field(default=None, ge=1, le=5)


if __name__ == "__main__":
    # 任务 2：逐个观察笔记中的七组输入。
    # 任务 3：观察模型 JSON Schema 的 status 描述和 required 列表。
    for item in (
        {},
        {"status": "reading"},
        {"status": None},
        {"status": "unknown"},
        {"rating": None},
        {"rating": 6},
        {"ratng": 5},
    ):
        try:
            print(
                BookshelfEntryUpdate.model_validate(item).model_dump(exclude_unset=True)
            )
        except ValidationError as exc:
            print(item, "=>", [(error["loc"], error["type"]) for error in exc.errors()])

    schema = BookshelfEntryUpdate.model_json_schema()
    print("schema", schema)
    print("status schema:", schema["properties"]["status"])
    print("required:", schema.get("required", []))
