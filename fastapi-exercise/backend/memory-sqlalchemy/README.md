# Memory SQLAlchemy：书单后端 ORM 化练习

这是 `fastapi-exercise/backend/memory` 的下一阶段练习位置：把内存存储换成 SQLAlchemy 持久化。当前只有脚手架和模型设计，主要实现尚未开始。

模型与业务范围已于 2026-11-03 重新规划：书目与个人书架记录分离，阶段2再增加个人标签。字段、约束、关系和验收场景见[模型与练习设计](DESIGN.md)；本目录的具体协作约定见[AGENTS.md](AGENTS.md)。

当前实现进度以根目录[学习背景](../../../学习背景.md)为准。

本目录属于[学习路线](../../../学习路线.md) S2（SQLAlchemy 三阶段）。S2 阶段3 起把书单接口迁到 ORM；阶段1、阶段2 的动手练习以 `sqlalchemy-exercise/` 的独立脚本为主。

## 与 S2 三阶段的关系

S2 阶段1（会用，SQLite+PostgreSQL 双库）与阶段2（正确用，PostgreSQL）在 `sqlalchemy-exercise/` 的独立脚本中完成；阶段3（接入 FastAPI 的生产基础）按[同一份模型设计](DESIGN.md)在本目录实现 ORM 模型，再接入 FastAPI 路由与 Session 管理。三阶段按顺序增加功能，不在阶段1一次实现全部扩展。

## 启动

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## 参考

- [学习路线 · S2](../../../学习路线.md)
- [学习资源候选](../../../学习资源候选.md)（阶段启动前选资源）(../../../学习资源候选.md)
- 已完成的内存版实现：[memory](../memory/README.md)；AI 参考实现：[memory-plus](../memory-plus/README.md)
