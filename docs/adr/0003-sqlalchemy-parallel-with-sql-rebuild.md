# ADR 0003：SQLAlchemy 卷1与 SQL 重建并行启动

- 状态：已采纳（Accepted）；其中“卷”术语与 SQLAlchemy 主资料提法随 [ADR 0004](0004-sqlalchemy-stages-and-video-first.md) 调整，SQL 每日顺序由 [ADR 0009](0009-sql-practice-order-and-doc-boundaries.md) 修订
- 日期：2026-11-02
- 决策者：学习者
- 相关文档：[学习路线](../../学习路线.md)、[学习背景](../../学习背景.md)、[SQLAlchemy 学习过程](../../sqlalchemy-exercise/学习过程.md)
- 修订：[ADR 0002](0002-route-replan-agent-personal-hub-java-pending.md) 的决策 7「并行纪律」

## 背景

ADR 0002 原要求 SQL 重建与 Python/FastAPI/Pydantic 复盘均通过后，才进入 SQLAlchemy。学习者于 2026-11-02 明确要求从本周开始学习 SQLAlchemy，同时每天完成一个 Week 0～3 的 Practice 或 Psets 单元，已经练习完成的单元不再整套练习。

## 决策

1. 从 2026-11-02 起，SQLAlchemy 以 M2 卷1为当前范围，与 M1 SQL 重建并行启动；不再把 M1 与 Python/FastAPI/Pydantic 副线全部通过作为卷1启动门槛。
2. SQL 每天只安排一个当前周尚未完成的 Practice 或 Psets 单元；每周仍按既定规范先官方 Psets、后原创 Practice，逐套检查。已完成的单元不整套重练，已到期的第③层抽查仍保留。
3. SQLAlchemy 按学习过程逐单元推进；卷2、卷3的范围与前进条件不因并行启动而取消。M1 与 M2 各自按三层标准验收。
4. Python/FastAPI/Pydantic 副线保持轻量，可后续回补，不阻塞当前 SQLAlchemy 卷1。

## 后果

**收益**

- 可以在 SQL 查询理解仍持续练习时，把同样的关系、约束与事务概念映射到 ORM，减少等待。
- 已完成的 SQL 练习不重复整套刷题，时间用于未完成内容与必要的间隔抽查。

**代价**

- 两条学习线共享每日精力，必须限制每日单元与题量，不能靠并行提前宣布掌握。
- SQLAlchemy 的复杂查询、约束和事务仍依赖 SQL 基础；暴露缺口时需回到对应 SQL 概念补充，不跳过验收。

## 触发复审的条件

1. 并行导致 SQL 或 SQLAlchemy 持续依赖提示、错误增多或当日负荷过高时，缩减 SQLAlchemy 单元内容或暂时回到单线。
2. SQL 主线完成后，再按学习过程安排 M2 卷2、卷3；调整这一衔接需同步更新路线与本记录。
