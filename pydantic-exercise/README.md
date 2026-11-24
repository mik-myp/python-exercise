# Pydantic 学习与练习

最近更新：2026-11-23

本目录保存 Pydantic v2 的书架场景笔记与练习脚本，覆盖字段校验、嵌套模型、输入/输出分离、部分更新、内存写回与 JSON Schema 对齐。

> 进度与阶段安排见 [学习背景](../学习背景.md) · [学习路线](../学习路线.md)。

## 环境准备

在 `pydantic-exercise/` 下按锁文件安装依赖，各篇笔记中的 `uv run --no-sync` 均复用该环境：

```bash
cd pydantic-exercise
uv sync --locked
```

## 目录与练习对照

顺序沿“01～04 字段规则 → 05～06 输入输出形状 → 07～09 部分更新 → 10～12 空值约束、写回与 Schema”组织：

| 笔记 | 主题 | 对应练习脚本 |
|---|---|---|
| [01：必填、默认值与可空](笔记/01-必填默认值与可空.md) | 必填/默认值/可空判定与字典/JSON 转换 | [01_bookshelf_create.py](exercise/01_bookshelf_create.py) |
| [02：字段范围约束](笔记/02-字段范围约束.md) | `Field(ge/le)` 区间约束与可空分支 | [02_bookshelf_rating.py](exercise/02_bookshelf_rating.py) |
| [03：限定阅读状态](笔记/03-限定阅读状态.md) | `Literal` 枚举值约束与状态迁移边界 | [03_bookshelf_status.py](exercise/03_bookshelf_status.py) |
| [04：字符串清理与长度](笔记/04-字符串清理与长度.md) | `StringConstraints` 先清理再限长 | [04_tag_create.py](exercise/04_tag_create.py) |
| [05：用户输入与公开输出](笔记/05-用户输入与公开输出.md) | 输入模型与公开响应模型分离 | [05_user_models.py](exercise/05_user_models.py) |
| [06：书架嵌套输出](笔记/06-书架嵌套输出.md) | 嵌套模型形态、结构化 `loc` 与空列表边界 | [06_bookshelf_public.py](exercise/06_bookshelf_public.py) |
| [07：区分未提交与空值](笔记/07-区分未提交与空值.md) | `exclude_unset=True` 与 `model_fields_set` | [07_bookshelf_update.py](exercise/07_bookshelf_update.py) |
| [08：合并评分更新](笔记/08-合并评分更新.md) | 副本合并、二次校验与浅拷贝/并发边界 | [08_apply_rating_update.py](exercise/08_apply_rating_update.py) |
| [09：拒绝额外输入](笔记/09-拒绝额外输入.md) | `ConfigDict(extra="forbid")` 防拼写静默忽略 | [09_rating_extra.py](exercise/09_rating_extra.py) |
| [10：状态可省略但不接受空值](笔记/10-状态可省略但不接受空值.md) | `field_validator(mode="before")` 与 Schema 差距 | [10_bookshelf_update_fields.py](exercise/10_bookshelf_update_fields.py) |
| [11：更新并写回内存记录](笔记/11-更新并写回内存记录.md) | 五阶段更新流与安全写回存储字典 | [11_update_and_save.py](exercise/11_update_and_save.py) |
| [12：未提供标记与接口描述](笔记/12-未提供标记与接口描述.md) | `MISSING` 哨兵对齐运行校验与 JSON Schema | [12_missing_schema.py](exercise/12_missing_schema.py) |
