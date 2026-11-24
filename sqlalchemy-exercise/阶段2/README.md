# 阶段 2 · 正确使用 SQLAlchemy

最近更新：2026-11-23

本阶段基于本机 PostgreSQL，通过 8 篇专题笔记与 28 个可运行脚本（`unit-2/`），依次建立项目基座、数据库约束、事务边界、加载成本、索引执行计划、ORM/Core/SQL 选型以及同步异步边界。

---

## 统一运行入口

进入 `sqlalchemy-exercise/unit-2/`，参考 [`.env.example`](../unit-2/.env.example) 创建本地 `.env`（不入库），将本机专用练习库 `sqlalchemy_stage2` 的连接串写入 `DATABASE_URL`（终端同名环境变量优先）：

```bash
cd sqlalchemy-exercise/unit-2

uv run python run_exercise.py list         # 查看可用脚本
uv run python run_exercise.py all          # 按顺序运行，不重置表
uv run python run_exercise.py all --reset  # 清空阶段 2 练习表后从零重放
uv run python run_exercise.py 0            # 只重置阶段 2 练习表
uv run python run_exercise.py status       # 查看各脚本前置依赖状态
```

> **安全边界**：`run_exercise.py` 的重置仅允许指向本机 PostgreSQL 的 `sqlalchemy_stage2`，会从 `public` 删除阶段 2 练习表及其 `CASCADE` 依赖对象。不要在该库存放其他项目数据，也不要使用自定义 `search_path`。

---

## 模块地图

| 模块 | 主题 | 对应脚本 |
|---|---|---|
| [01 项目基座与配置](01-项目基座与配置.md) | `.env`、`Engine`、`SessionLocal` 与第一张 ORM 表 | `01`～`04` |
| [02 结构约束与关系拆分](02-结构约束与迁移.md) | `CHECK`、`UNIQUE`、`ForeignKey` 与 `relationship()` | `05`～`09` |
| [03 事务边界与失败恢复](03-事务边界与失败恢复.md) | 单事务、`flush` vs `commit`、回滚对象状态与异常速查 | `10`～`14` |
| [04 加载策略与查询成本](04-加载策略与查询成本.md) | 懒加载 N+1、`selectinload()` 与 `joinedload()` | `15`～`18` |
| [05 索引与执行观察](05-索引与执行观察.md) | `EXPLAIN` / `EXPLAIN ANALYZE`、`ANALYZE` 与选择性对照 | `19`～`20` |
| [06 ORM、Core 与原生 SQL 选型](06-ORM-Core-SQL选型.md) | 三层入口、部分列、`text()` 防注入与七类高频场景 | `21`～`22` |
| [07 PostgreSQL 方言与同步异步](07-PostgreSQL与同步异步.md) | 同步阻塞、事件循环、async 成本与 `ON CONFLICT` | `23`～`25` |
| [08 书单正确性综合](08-书单正确性综合.md) | 事务导入、列表选型与单书改名端到端核对 | `26`～`28` |

---

相关入口：[阶段 1 导读](../阶段1/README.md) · [学习背景](../../学习背景.md) · [学习路线](../../学习路线.md)
