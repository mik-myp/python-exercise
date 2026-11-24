# 阶段 1 · SQLAlchemy Core / ORM 基础与双库

最近更新：2026-11-23

本目录用 8 篇专题笔记串起 SQLAlchemy 2.x 的核心心智模型：从连接池与结构映射，到事务写路径、结果形状、关系加载、失败恢复与 SQLite/PostgreSQL 双库对照。当前进度见 [学习背景](../../学习背景.md)，复习定位可使用 [阶段 1 诊断](../unit-1/diagnose-11-17.md)。

---

## 运行脚本

阶段 1 脚本默认在 `unit-1/` 目录内运行，让相对路径的 `unitNN.db` 稳定落在该目录：

```bash
cd sqlalchemy-exercise/unit-1
uv run python 01_environment_and_sqlite.py
```

脚本 `20` 与 `21` 支持通过 `RUN_POSTGRES=1` 和 `DATABASE_URL` 切换至本机隔离 PostgreSQL 库（见 [模块 08](08-双库与综合应用.md#本机-postgresql-隔离实验命令)）。

---

## 模块地图

| 模块 | 核心问题 | 对应脚本（`unit-1/`） |
|---|---|---|
| [01 执行与观察](01-执行与观察.md) | 一条 SQL 从 Python 到数据库经历了什么？ | `01`～`03` |
| [02 结构映射](02-结构映射.md) | Core `Table` 和 ORM `Model` 如何描述同一张表？ | `05`、`11`、`12` |
| [03 写路径与事务](03-写路径与事务.md) | Core 语句和 ORM 对象何时真正写库？ | `04`、`06`、`08`、`13`、`14` |
| [04 读路径与结果形状](04-读路径与结果形状.md) | `select()` 与结果读取 API 如何决定返回形状？ | `03`、`06`、`07`、`15`、`16` |
| [05 关系表达](05-关系表达.md) | 外键、JOIN、`relationship()` 各自负责什么？ | `09`、`10`、`17` |
| [06 加载与对象生命周期](06-加载与对象生命周期.md) | 为什么 Session 关闭后有的属性能读、有的报错？ | `13`、`18` |
| [07 失败与恢复](07-失败与恢复.md) | 约束失败和回滚后，对象与数据库分别处于什么状态？ | `08`、`14`、`19` |
| [08 双库与综合应用](08-双库与综合应用.md) | 同一套模型如何落地 SQLite / PostgreSQL 与三表书架？ | `20a`、`20`、`21` |

---

## 知识点快速索引

| 知识点 | 所在模块 |
|---|---|
| `Engine`、连接池、`text()`、绑定参数防注入 | [模块 01](01-执行与观察.md) |
| `Table` / `Model` 对照、`create_all()`、`default` / `server_default` / `onupdate` | [模块 02](02-结构映射.md) |
| `connect()` / `begin()`、`flush` / `commit` / `rollback`、对象状态机 | [模块 03](03-写路径与事务.md) |
| `Result` 消费矩阵、`scalars()` 陷阱、ORM 实体 vs 投影、聚合 `GROUP BY` / `HAVING` | [模块 04](04-读路径与结果形状.md) |
| `ForeignKey`、SQLite `PRAGMA foreign_keys`、JOIN 计数、`relationship()` 与 `back_populates` | [模块 05](05-关系表达.md) |
| Identity Map、懒加载、过期属性、`DetachedInstanceError` | [模块 06](06-加载与对象生命周期.md) |
| `dirty` / `deleted`、`PendingRollbackError`、回滚后对象状态 | [模块 07](07-失败与恢复.md) |
| SQLite vs PostgreSQL 编译与运行时差异、三表书架与表级约束 | [模块 08](08-双库与综合应用.md) |
