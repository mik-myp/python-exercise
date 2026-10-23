# Pydantic 学习与练习

这里保存 Pydantic v2 的基础示例、三组带内置检查的练习和参考实现，重点覆盖模型校验、字段约束、嵌套模型、验证器、序列化、`TypeAdapter`、`validate_call` 与 Pydantic dataclass。

资料存在或参考答案可运行，不代表学习者已经完成练习或掌握对应内容；实际学习进度以根目录[学习背景](../学习背景.md)为准。

## 环境

```bash
cd pydantic-exercise
uv sync
```

## 内容

| 路径 | 用途 |
|---|---|
| `base.py` | `BaseModel`、默认值、序列化和校验错误 |
| `base-field.py` | 字段约束、验证器、计算字段和敏感类型 |
| `base-nesting.py` | 嵌套模型、列表字段和结构化数据 |
| `exercise/01_basemodel.py` | 基础模型、默认值、序列化与嵌套练习 |
| `exercise/02_fields_validators.py` | 字段约束、自定义验证与额外字段限制 |
| `exercise/03_typeadapter_and_more.py` | `TypeAdapter`、函数校验、dataclass 与 LLM JSON 示例 |
| `solutions/` | 与三组练习对应的参考实现 |

## 运行

逐个运行练习。文件末尾会执行内置检查，并显示通过数量：

```bash
uv run python exercise/01_basemodel.py
uv run python exercise/02_fields_validators.py
uv run python exercise/03_typeadapter_and_more.py
```

参考答案用于卡住时对照：

```bash
uv run python solutions/01_basemodel.py
uv run python solutions/02_fields_validators.py
uv run python solutions/03_typeadapter_and_more.py
```

建议先在练习文件中独立尝试，再按具体失败点阅读对应答案。内置检查只验证这些文件中的目标行为，不等同于完整测试或掌握证明。
