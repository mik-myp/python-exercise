# Memory SQLAlchemy：数据库版书架后端练习

最近更新：2026-11-19

本目录是 S2 阶段3由学习者从零实现数据库版 v2 的位置。S3 内存版 v1 完成后，以其学习成果为基础接入 SQLAlchemy，并按[数据库版设计](DESIGN.md)与[共同接口契约](../API.md)实现功能。当前实际进度见[学习背景](../../../学习背景.md)。

真实服务的启动命令随学习者实现应用入口后补入。前端 Mock 可独立运行，见[启动说明](../../frontend/README.md)。

## 目录入口

- [项目协作约定](AGENTS.md)：学习者与 AI 的分工及检查方式。
- [SQLAlchemy 阶段3导读](../../../sqlalchemy-exercise/阶段3/README.md)：模块顺序与前置知识。
- [内存版练习](../memory/README.md)：S3 的 v1 学习位置。
- `pyproject.toml`、`uv.lock`、`.python-version`：保留的 Python 环境配置。

数据库版新增知识随 SQLAlchemy 阶段 3 讲义记录；已讲认证等内容从[内存版学习笔记](../memory/README.md#学习笔记)回查。

## 本机数据库连接

使用独立的本机 PostgreSQL 数据库 `memory_v2` 和练习账号 `memory_v2_app`，不复用阶段 2 的 `sqlalchemy_stage2` 或管理员账号。若库和账号尚未创建，确认本机 PostgreSQL 已启动，将 `LOCAL_ADMIN` 换成本机有权创建角色和数据库的账号，再执行：

```bash
createuser -h 127.0.0.1 -p 5432 -U LOCAL_ADMIN --pwprompt memory_v2_app
createdb -h 127.0.0.1 -p 5432 -U LOCAL_ADMIN --owner=memory_v2_app memory_v2
```

`--pwprompt` 交互式设置新练习账号的密码；`--owner` 指定库的所有者。命令只在首次准备且对应对象不存在时运行，不重置已有数据库。本机端口不是 `5432` 时，命令与配置都改用实际端口。

从本目录运行 `uv sync --locked` 可同步已声明依赖。第一次编写连接代码时，若尚未声明相应依赖，运行 `uv add 'psycopg[binary]>=3.3' 'python-dotenv>=1.2.4'`。`psycopg` 是 Python 与 PostgreSQL 通信的驱动，`python-dotenv` 负责把本地文件中的配置载入进程环境。

在本目录的 `.env` 中配置以下变量，将 `PASSWORD` 替换为练习账号的密码：

```dotenv
DATABASE_URL=postgresql+psycopg://memory_v2_app:PASSWORD@127.0.0.1:5432/memory_v2
```

`+psycopg` 让 SQLAlchemy 选用 Psycopg 3 驱动。密码含 `@` 等 URL 特殊字符时按 [SQLAlchemy 的 URL 规则](https://docs.sqlalchemy.org/en/21/core/engines.html#escaping-special-characters-such-as-signs-in-passwords)编码，例如 `@` 写作 `%40`。`.env` 已被 Git 忽略，不输出或提交完整 URL。`load_dotenv()` 默认不覆盖终端已有的同名变量；若当前终端残留阶段 2 的 `DATABASE_URL`，先在该终端取消旧值（`unset DATABASE_URL`）。
