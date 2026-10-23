# Memory：个人书单后端练习

这是学习者自行实现的 FastAPI 内存版个人书单后端，用于练习注册、登录、JWT 认证、书本 CRUD、用户归属和 PATCH 部分更新。数据只保存在当前 Python 进程内，服务重启后清空。

本阶段以[内存书单后端练习计划](../../docs/superpowers/plans/2026-10-14-memory-books-api.md)为实施依据，以[项目协作约定](AGENTS.md)和[错题速查](MISTAKES.md)为学习与检查入口。`../memory-plus/` 是 AI 参考实现，不用于替代本目录中的自主练习。

## 启动

在 `fastapi-exercise/backend/memory` 目录运行：

```bash
uv sync
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

接口文档：<http://127.0.0.1:8000/docs>

## 接口

| 方法 | 路径 | 认证 | 用途 |
|---|---|---|---|
| `GET` | `/health` | 否 | 健康检查 |
| `POST` | `/user/register` | 否 | 注册 |
| `POST` | `/user/login` | 否 | 表单登录并取得 Bearer token |
| `GET` | `/user/me` | 是 | 当前用户 |
| `GET` | `/books/` | 是 | 当前用户书单 |
| `POST` | `/books/` | 是 | 创建书本 |
| `GET` | `/books/{book_id}` | 是 | 查询自己的书本 |
| `PATCH` | `/books/{book_id}` | 是 | 部分更新 |
| `DELETE` | `/books/{book_id}` | 是 | 删除书本，成功返回 204 |

## 代码结构

| 路径 | 内容 |
|---|---|
| `main.py` | 应用入口与路由挂载 |
| `model/user.py` | 用户输入、存储、公开模型与令牌模型 |
| `model/book.py` | 书本创建、更新、存储与公开模型 |
| `router/user.py` | 注册、登录、JWT 与当前用户依赖 |
| `router/book.py` | 书本 CRUD 与当前用户归属 |
| `mistakes/` | 按主题保留的错误现场、修正与概念说明 |

当前阶段不编写或运行自动化测试，也不把 `/docs` 手动验收作为自动完成证明。代码是否运行、接口行为如何，应以实际执行记录为准。
