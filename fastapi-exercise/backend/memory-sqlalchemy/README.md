# Memory SQLAlchemy：书单后端 ORM 化练习

最近更新：2026-11-11

这里是 S2 阶段3的 ORM 化练习位置。在 S3 完成 `memory` 重做后，以重做成果为起点，把内存存储换成 SQLAlchemy 持久化。当前只有脚手架和模型设计。

字段、约束、关系和验收场景见[模型与练习设计](DESIGN.md)；本目录的协作约定见[AGENTS.md](AGENTS.md)。

当前实现进度以根目录[学习背景](../../../学习背景.md)为准。

本目录属于[学习路线](../../../学习路线.md) S2（SQLAlchemy 三阶段）。S2 阶段3 起把书单接口迁到 ORM；阶段1、阶段2 的动手练习以 `sqlalchemy-exercise/` 的独立脚本为主。

## 与 S2 三阶段的关系

S2 阶段1和阶段2在 [`sqlalchemy-exercise/`](../../../sqlalchemy-exercise/README.md) 使用独立脚本。阶段3在本目录实现 ORM 模型并接入 FastAPI 路由与 Session，模块顺序见[阶段3大纲](../../../sqlalchemy-exercise/阶段3.md)。

## 启动

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## 参考

- [学习路线 · S2](../../../学习路线.md)
- 内存版练习：[memory](../memory/README.md)；AI 参考实现：[memory-plus](../memory-plus/README.md)
