# Memory v2 · 23：轻量路由拆分、统一配置与 CORS 配置

最近更新：2026-12-03

有了自动化测试兜底，现在可以放心地把前面攒下来的 3 个工程痛点一次理顺：

1. **环境变量散落多处**：`app/db.py` 和 `app/security.py` 各自调了一遍 `load_dotenv()`，且 `echo=True` 一直满屏刷 SQL；
2. **`app/main.py` 膨胀到近 700 行**：认证、标签、书架 15 个路由全挤在一个文件里，找接口和加新功能都要来回翻；
3. **浏览器跨域拦截**：准备接前端联调时，浏览器会因为同源策略拦下 `http://localhost:5173` 发往 `http://127.0.0.1:8002` 的请求。

---

## 1. 抽出统一配置入口（[app/config.py](../app/config.py)）

把 `.env` 读取集中到一个最底层模块，同时把 `DATABASE_ECHO` 改成默认关闭，并补上 `CORS_ORIGINS`：

```python
"""读取当前进程配置，进程环境变量优先于本地 .env。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 1. 加载项目根目录 .env（默认不覆盖进程里已经显式设置的变量）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 2. 数据库连接地址（应用和 Alembic 迁移都依赖它，缺失直接报错）
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")

# 3. JWT 签名密钥（由 security.py 在使用认证功能时校验，避免纯迁移命令被它阻塞）
SECRET_KEY = os.getenv("SECRET_KEY")

# 4. SQL 日志开关：默认关闭，排查慢查询或 SQL 细节时再设为 true
DATABASE_ECHO = os.getenv("DATABASE_ECHO", "false").lower() == "true"

# 5. 允许跨域访问的前端源列表（逗号分隔，协议 + 主机 + 端口必须完全匹配）
raw_cors_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CORS_ORIGINS = [
    origin.strip() for origin in raw_cors_origins.split(",") if origin.strip()
]
```

> **为什么不在 `config.py` 里强制检查 `SECRET_KEY`？** 执行 `alembic upgrade head` 只需要 `DATABASE_URL`，不需要 JWT 密钥；把 `SECRET_KEY` 的非空检查留在 `app/security.py`，可以避免纯数据库迁移被无关配置卡住。

随后 [app/db.py](../app/db.py) 和 [app/security.py](../app/security.py) 都删掉各自的 `load_dotenv(...)`，直接 `from app.config import ...`。

---

## 2. 按业务资源做轻量路由拆分（`APIRouter`）

拆路由的原则很克制：**只搬家，不改业务逻辑**。把原 `app/main.py` 里的路由函数原封不动按资源搬进 `app/routers/` 下的 3 个文件：

- [app/routers/auth.py](../app/routers/auth.py)：注册、登录、当前用户（`/auth/register`、`/auth/login`、`/users/me`）；
- [app/routers/tags.py](../app/routers/tags.py)：个人标签增删改查；
- [app/routers/entries.py](../app/routers/entries.py)：书架记录增删改查、列表分页与标签多对多关联。

每个文件顶部只多一行 `APIRouter` 声明，路由装饰器从 `@app.post("/api/v2/tags", ...)` 改成 `@router.post("/tags", ...)`：

```python
router = APIRouter(prefix="/api/v2", tags=["tags"])
```

原来 700 行的 [app/main.py](../app/main.py) 立刻瘦身成不到 50 行的总装入口：只留创建 `app`、挂 CORS、全局 422 脱敏处理器、健康检查以及 `app.include_router(...)`：

```python
app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
```

拆完立刻跑一遍 `uv run pytest -q`，所有路由行为 100% 与拆之前一致。

---

## 3. 配置最小权限 `CORSMiddleware`（[app/main.py](../app/main.py)）

前端跑在 `http://localhost:5173`（或 `http://127.0.0.1:5173`），后端跑在 `http://127.0.0.1:8002`，端口不同即属于跨域。在 `app/main.py` 挂上官方中间件：

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["WWW-Authenticate"],
)
```

### 两个经典 CORS 坑

- **白名单里不能只写 `localhost` 忘了 `127.0.0.1`**：浏览器眼中 `http://localhost:5173` 和 `http://127.0.0.1:5173` 是两个完全不同的源，地址栏换一个就会触发跨域拒绝。
- **携带 `Authorization: Bearer ...` 或发 `PATCH` 请求时，浏览器会先发一条 `OPTIONS` 预检请求**：所以 `allow_methods` 必须包含 `PATCH`、`PUT`、`DELETE`，`allow_headers` 必须放行 `Authorization` 和 `Content-Type`，否则预检直接返回 `400`。
- **`expose_headers=["WWW-Authenticate"]`**：默认情况下前端 JS 只能读取少数安全响应头；把 `WWW-Authenticate` 显式暴露出去，前端在收到 `401` 时才能读到该头。
