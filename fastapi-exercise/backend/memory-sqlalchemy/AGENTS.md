# Memory SQLAlchemy 学习协作约定

最近更新：2026-11-17

- 本目录的模型范围、业务规则与项目边界以 [DESIGN.md](DESIGN.md)及[共同接口契约](../API.md)为设计依据；学习顺序见 [SQLAlchemy 学习入口](../../../sqlalchemy-exercise/README.md)。阶段3的讲义目录在[阶段3](../../../sqlalchemy-exercise/阶段3.md)，本目录是其唯一练习位置。
- 学习者亲手实现 ORM 模型、Session、业务路由。AI 默认提供思路、提示和检查，不提前把 `models.py` 等文件填成参考实现。模块01先讲稳定约束命名，模块02先讲生成器、`yield` 依赖和 `def`/`async def` 运行边界，再布置对应模型或 Session 依赖代码。测试按路线 D2 修订不在本阶段（S9 学习者先写 5～10 个核心测试，再由 AI 补全），Alembic 归 S4。
- 学习者明确要求完整解答时才提供对应实现；检查时先报告问题，不直接覆盖学习者代码。
- 两版是独立的后端练习，未经学习者要求不修改 `../memory/` 来配合本设计。
