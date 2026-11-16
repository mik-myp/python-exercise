"""Pydantic 书架新题 11：更新并写回内存中的书架记录。

讲解、模型规则、固定输入与预期行为见 ../笔记/11-更新并写回内存记录.md。
模型和更新逻辑由学习者填写；不包含参考答案。
"""

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from typing import Any, Literal


# 任务 1：定义更新输入与完整记录模型，可复用之前自己的模型并按需添加导入。
# 任务 2：实现可复用的更新逻辑；校验成功后把普通字典写回 entries。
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


class EntryStored(BaseModel):
    entry_id: str
    status: Literal["want", "reading", "finished"]
    rating: int | None = Field(ge=1, le=5)


def update(entries: dict, entry_id: str, update_data: dict):
    entry_data: dict = entries.get(entry_id)
    if entry_data is None:
        raise ValueError(f"目标 ID 为 {entry_id} 的数据不存在")
    change = BookshelfEntryUpdate.model_validate(update_data).model_dump(
        exclude_unset=True
    )
    candidate = entry_data.copy()
    candidate.update(change)
    final_data = EntryStored.model_validate(candidate).model_dump()
    entries[entry_id] = final_data

    print("原数据：", entry_data)
    print("提交字段：", change)
    print("候选数据：", candidate)
    print("重新校验：", EntryStored.model_validate(candidate).model_dump())


if __name__ == "__main__":
    # 任务 3：每个场景从相同的初始数据出发，输出结果和更新后的 entries。

    for data in (
        {},
        {"rating": None},
        {"status": "finished", "rating": 5},
        {"status": None},
        {"rating": 6},
        {"ratng": 5},
    ):
        try:
            entries = {
                "entry-1": {"entry_id": "entry-1", "status": "reading", "rating": 4}
            }
            update(entries, "entry-1", data)
        except ValidationError as exc:
            print([(error["loc"], error["type"]) for error in exc.errors()])
        finally:
            print("写回后的 entries ", entries)

    try:
        entries = {"entry-1": {"entry_id": "entry-1", "status": "reading", "rating": 4}}
        existing = update(entries, "missing", {})
    except ValueError as exc:
        print(exc)
    finally:
        print("写回后的 entries ", entries)
