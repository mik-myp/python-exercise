# 阶段2 · 正确使用 SQLAlchemy

最近更新：2026-11-10（阶段2改为可从零重放的问题驱动结构）。

## 读者画像

- 你有前端开发经验，Python 基础可用，但后端工程和数据库生命周期仍按初学者处理。
- 你已经接触过 Core、ORM、Session、SQLite 与 PostgreSQL，但对象状态、SQL 时机和关系加载仍需逐步巩固。
- 本阶段不默认你已经掌握外键、约束、事务组合、迁移或执行计划；每个概念先解释，再进入脚本。

## 从零重放

```bash
cd sqlalchemy-exercise/unit-2
uv run python 00_reset_database.py
```

然后按脚本编号 `01` → `14` 顺序运行。`00` 只用于学习重放，会删除阶段2练习表。

## 学习主线

| 阶段 | 表 / 脚本 | 你要学会什么 |
|---|---|---|
| 项目基座 | `01`～`04` | 配置、Engine、Session 工厂、第一张单表 |
| 结构演进 | `05`～`09` | CHECK、UNIQUE、外键、relationship |
| 事务边界 | `10`～`14` | 共同提交、整体回滚、rollback 后状态 |
| 后续模块 | 未开始 | 加载策略、索引、ORM/Core/SQL 选型、同步异步 |

## 代码文件什么时候打开

初学阶段不要一开始打开所有文件。按阅读顺序逐步打开，可以避免提前遇到尚未解释的 API：

| 学习位置 | 先打开 | 暂不打开 |
|---|---|---|
| 模块1 `01`～`04` | `db.py`、`intro_models.py` | `constraint_models.py`、`relationship_models.py` |
| 模块2 CHECK / UNIQUE | `constraint_models.py` | `relationship_models.py` |
| 模块2 外键 / relationship | `relationship_models.py` | 无 |
| 模块3 事务 | 继续看 `relationship_models.py` 和编号脚本 | 不引入新模型 |

模型文件按知识边界拆分。`constraint_models.py` 同时包含 CHECK 和 UNIQUE 两个阶段，因为 UNIQUE 表仍要保留评分规则；讲解时先只看 `RatingNote`，进入来源唯一后再看 `SourceNote`。

## 表结构阶段

| 表 | 引入位置 | 目的 |
|---|---|---|
| `base_reading_notes` | `03` | 最小 ORM 单表 |
| `rating_reading_notes` | `05` | 增加 CHECK |
| `source_reading_notes` | `06` | 增加 UNIQUE |
| `books` / `reading_notes` | `07` | 外键与一对多 |

这些表是学习阶段快照，不是生产迁移历史。Alembic 已移除，等真实 schema 演进需求出现后再重新引入。

## 模块地图

| 模块 | 核心问题 | 状态 |
|---|---|---|
| [01 项目基座与配置](01-项目基座与配置.md) | 独立脚本如何变成可维护入口？ | 已完成 |
| [02 结构约束与关系拆分](02-结构约束与迁移.md) | 表结构如何保证合法并表达关系？ | 已完成 |
| [03 事务边界与失败恢复](03-事务边界与失败恢复.md) | 多条记录如何共同成功或失败？ | 已完成 |
| [04 加载策略与查询成本](04-加载策略与查询成本.md) | 关系查询为什么产生大量 SQL？ | 暂停 |
| [05 索引与执行观察](05-索引与执行观察.md) | 查询慢时应观察什么？ | 未开始 |
| [06 ORM Core SQL 选型](06-ORM-Core-SQL选型.md) | 何时选 ORM、Core 或 SQL？ | 未开始 |
| [07 PostgreSQL 与同步异步](07-PostgreSQL与同步异步.md) | 方言和执行模型如何选择？ | 未开始 |
| [08 书单正确性综合](08-书单正确性综合.md) | 结构、事务和加载如何整合？ | 未开始 |
