# Memory SQLAlchemy：数据库版书架后端练习

最近更新：2026-11-17

本目录是 S2 阶段3由学习者从零实现数据库版 v2 的位置。S3 内存版 v1 完成后，以其学习成果为基础接入 SQLAlchemy，并按[数据库版设计](DESIGN.md)与[共同接口契约](../API.md)实现功能。当前实际进度见[学习背景](../../../学习背景.md)。

真实服务的启动命令随学习者实现应用入口后补入。前端 Mock 可独立运行，见[启动说明](../../frontend/README.md)。

## 目录入口

- [项目协作约定](AGENTS.md)：学习者与 AI 的分工及检查方式。
- [SQLAlchemy 阶段3大纲](../../../sqlalchemy-exercise/阶段3.md)：模块顺序与前置知识。
- [内存版练习](../memory/README.md)：S3 的 v1 学习位置。
- `pyproject.toml`、`uv.lock`、`.python-version`：保留的 Python 环境配置。

需要准备已有依赖时，在本目录运行 `uv sync --locked`。数据库连接配置随阶段 3 的应用基座学习引入。

数据库版新增知识随 SQLAlchemy 阶段 3 讲义记录；已讲认证等内容从[内存版学习笔记](../memory/README.md#学习笔记)回查。
