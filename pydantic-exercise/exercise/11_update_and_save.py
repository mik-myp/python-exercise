"""Pydantic 书架练习 11：更新并写回内存中的书架记录。

对应笔记：../笔记/11-更新并写回内存记录.md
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


class EntryStored(BaseModel):
    entry_id: str
    status: Literal["want", "reading", "finished"]
    rating: int | None = Field(ge=1, le=5)


def update(
    entries: dict[str, dict[str, Any]],
    entry_id: str,
    update_data: dict[str, Any],
) -> dict[str, Any]:
    entry_data = entries.get(entry_id)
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
    print("重新校验：", final_data)
    # 返回副本，防止调用方修改返回字典时反向污染 entries 中的存储记录
    return final_data.copy()


if __name__ == "__main__":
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
            returned = update(entries, "entry-1", data)
            returned["status"] = "tampered"
            assert entries["entry-1"]["status"] != "tampered"
        except ValidationError as exc:
            print([(error["loc"], error["type"]) for error in exc.errors()])
        finally:
            print("写回后的 entries ", entries)

    try:
        entries = {"entry-1": {"entry_id": "entry-1", "status": "reading", "rating": 4}}
        update(entries, "missing", {})
    except ValueError as exc:
        print(exc)
    finally:
        print("写回后的 entries ", entries)
