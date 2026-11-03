# Memory SQLAlchemy：书单后端 ORM 化练习

这是 `fastapi-exercise/backend/memory` 的下一阶段练习位置：把内存存储换成 SQLAlchemy 持久化。当前只有脚手架，主要实现尚未开始。

## 状态

| 项 | 状态 |
|---|---|
| 目录与依赖 | 已建立（`uv`、FastAPI、SQLAlchemy 2.x） |
| `main.py` | 仅有一个占位路由 |
| `database.py`、`models.py` | 只有待填写的注释 |
| 迁移、测试、业务路由 | 未开始 |

本目录属于[学习路线](../../../学习路线.md) M2（SQLAlchemy 三阶段）。M2 阶段3 起把书单接口迁到 ORM；阶段1、阶段2 的动手练习以 `sqlalchemy-exercise/` 的独立脚本为主，因此这里保留为迁移位置，不代表 M2 已经开始。

## 与 M2 三阶段的关系

M2 阶段1（会用，SQLite+PostgreSQL 双库）与阶段2（正确用，PostgreSQL）在 `sqlalchemy-exercise/` 的独立脚本中完成；阶段3（接 FastAPI 上生产）把相同的映射与 Session 用法迁移到本目录的 FastAPI 路由中。

## 启动

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## 参考

- [学习路线 · M2](../../../学习路线.md)
- [学习资源候选 · M2](../../../学习资源候选.md)
- 已完成的内存版实现：[memory](../memory/README.md)；AI 参考实现：[memory-plus](../memory-plus/README.md)
