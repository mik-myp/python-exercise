# ADR 0007：SQLAlchemy 主线拆分——视频 M2-08 承担 Core 段，ORM 段以官方教程 + M2-09 为主线

- 状态：已采纳；资料分工继续有效；阶段1顺序主线和固定单元映射由 [ADR 0010](0010-sqlalchemy-stage1-problem-modules.md) 修订
- 日期：2026-11-03
- 最近更新：2026-11-17
- 决策者：学习者（委托 AI 定夺）
- 相关文档：[SQLAlchemy 现行入口](../../sqlalchemy-exercise/README.md)、旧 `guide.md`（已由三份阶段讲义取代）、[现行选资料流程](../../规范.md#阶段主资料选择)、[学习路线](../../学习路线.md)
- 修订：[ADR 0004](0004-sqlalchemy-stages-and-video-first.md) 决策 2 中"单一视频为顺序主线"的部分

## 背景

学习者完整观看 M2-08 视频并截图核对，发现该视频实质是一条 **Core 路线**：`create_engine` → `text()`/`execute()`（无 `with`）→ `MetaData`/`Table`/`Column` → Core insert/select/update/delete → `ForeignKey`/join；唯一的 ORM 元素是 `Session`，且被用来执行原生 text SQL 的混搭写法。这与阶段1"会用 ORM"的目标不符，触发 ADR 0004 的复审条件（视频主线经验证与目标讲法不一致）。

## 决策

1. M2 主线拆分：M2-08 只承担阶段1 Core 段（单元 1~4：Engine/原生 SQL/Core 表/Core CRUD/Core join）的顺序主线；单元 5（with 连接管理）与单元 6~10（ORM 段）以官方 [Unified Tutorial](https://docs.sqlalchemy.org/en/latest/tutorial/)、[ORM Quick Start](https://docs.sqlalchemy.org/en/latest/orm/quickstart.html)、[Session Basics](https://docs.sqlalchemy.org/en/latest/orm/session_basics.html) 为主线，M2-09（Mapped 专讲）与 M2-06（关系）为视频补充；AI 讲义随堂。
2. 视频中的偏差在讲义中标注修正：`str`/`int` 非 SQL 类型；`psycopg2` 换 `psycopg3`；`Session.execute(text(...))` 混搭标为"认识即可"；全程无 `with` 也无 `close` 的代价。
3. 阶段1 单元由 9 扩展为 13：Core 段（1~5）+ ORM 段（6~10）+ 双库/书单/重跑（11~13）；阶段2/阶段3 单元号顺延为 14~19、20~22。

## 后果

- 收益：Core 段为 M1→ORM 提供自底向上的过渡（`Table`/`Column` 正是 ORM 映射的底层）；视频的 SQLite→PostgreSQL 切换当双库教材；ORM 段回到官方教程守住版本与边界。
- 代价：阶段1 时长约增加 4 个单元（Core 段）；需要维护"视频 Core 段 + 官方教程 ORM 段"的双主线映射。

## 触发复审的条件

1. 学习者认为 Core 段与 M1 重复度过高时，可把单元 1~4 压缩为速览版。
2. 视频被替换或学习者想回到"单视频主线"时，回到本 ADR 重新决策。
