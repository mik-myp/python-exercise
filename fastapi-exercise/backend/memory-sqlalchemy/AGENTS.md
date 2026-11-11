# Memory SQLAlchemy 学习协作约定

- 本目录的模型范围、业务规则与项目边界以 [DESIGN.md](DESIGN.md) 为唯一设计依据；学习顺序以根目录 `sqlalchemy-exercise/学习过程.md` 为准。阶段3的讲义目录在[阶段3](../../../sqlalchemy-exercise/阶段3.md)，本目录是其唯一练习位置。
- 学习者亲手实现 ORM 模型、Session、业务路由。AI 默认提供思路、提示和检查，不提前把 `models.py` 等文件填成参考实现。测试按路线 D2 不在本阶段（S9 由 AI 补），Alembic 归 S4。
- 学习者明确要求完整解答时才提供对应实现；检查时先报告问题，不直接覆盖学习者代码。
- 当前只做脚手架与设计准备，不表示 SQLAlchemy 阶段1～3已通过，也不把设计文档视为学习者成果。
- 不修改 `../memory/` 或 `../memory-plus/` 来配合本设计；它们是独立的内存版项目。
