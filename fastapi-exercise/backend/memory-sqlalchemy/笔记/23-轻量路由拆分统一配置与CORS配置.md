# Memory v2 · 23：轻量路由拆分、统一配置与 CORS 配置

最近更新：2026-12-09

有了自动化测试兜底，现在可以放心地把前面攒下来的 3 个工程痛点一次理顺：

1. **环境变量散落多处**：`app/db.py` 和 `app/security.py` 各自调了一遍 `load_dotenv()`，且 `echo=True` 一直满屏刷 SQL；
2. **`app/main.py` 膨胀到近 700 行**：认证、标签、书架 15 个路由全挤在一个文件里，找接口和加新功能都要来回翻；
3. **浏览器跨域拦截**：准备接前端联调时，浏览器会因为同源策略拦下 `http://localhost:5173` 发往 `http://127.0.0.1:8002` 的请求。

---

## 1. 抽出统一配置入口（[app/config.py](../app/config.py)）

把 `.env` 读取集中到一个最底层模块，同时把 `DATABASE_ECHO` 改成默认关闭，并补上 `CORS_ORIGINS`：

> **演进提示**：下面记录的是本步抽出的基础配置；后续新增业务或外部服务配置时，按同样原则继续在此文件末尾增量追加即可。

```python
"""读取当前进程配置，进程环境变量优先于本地 .env。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 1. 加载项目根目录 .env（默认 override=False，进程里已显式传入的变量优先级更高，不会被 .env 覆写）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 2. 数据库连接地址（应用和 Alembic 迁移都依赖它，缺失直接抛错停机，绝不带着空地址往下跑）
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")

# 3. JWT 签名密钥（仅读取，延迟到 app/security.py 真正签发/验签时再做非空校验，避免纯迁移命令被它阻塞）
SECRET_KEY = os.getenv("SECRET_KEY")

# 4. SQL 日志开关：默认关闭保持终端清爽，排查慢查询或 SQL 细节时再临时设为 true
#    注意 os.getenv 返回的是字符串（"false" 在 Python 里 bool("false") 是 True！），必须显式比对 .lower() == "true"
DATABASE_ECHO = os.getenv("DATABASE_ECHO", "false").lower() == "true"

# 5. 允许跨域访问的前端源列表（逗号分隔，去掉首尾空格并过滤空串；协议 + 主机 + 端口必须完全匹配）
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

每个文件顶部只多一行 `APIRouter` 声明（类似 Express 的 `express.Router()`），路由装饰器从 `@app.post("/api/v2/tags", ...)` 改成 `@router.post("/tags", ...)`：

```python
# prefix 会自动拼在当前文件所有路由路径前面；tags 用于在 /docs Swagger 文档里分组
router = APIRouter(prefix="/api/v2", tags=["tags"])
```

原来 700 行的 [app/main.py](../app/main.py) 立刻瘦身成不到 50 行的总装入口：只留创建 `app`、挂 CORS、全局 422 脱敏处理器、健康检查以及 `app.include_router(...)`：

```python
# 将各资源子路由统一挂载到主应用；新增资源时只需加一行 include_router，不动旧路由文件
app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
```

拆完立刻跑一遍 `uv run pytest -q`，所有路由行为 100% 与拆之前一致。

---

## 3. 配置最小权限 `CORSMiddleware`（[app/main.py](../app/main.py)）

前端跑在 `http://localhost:5173`（或 `http://127.0.0.1:5173`），后端跑在 `http://127.0.0.1:8002`，端口不同即属于跨域。

当浏览器发起带 `Authorization: Bearer ...` 或 `PATCH` 方法的跨域请求时，真实链路会先自动走一次预检（Preflight）：

```text
1. 浏览器先自动发 OPTIONS /api/v2/entries/123
   携带 Origin: http://localhost:5173
       Access-Control-Request-Method: PATCH
       Access-Control-Request-Headers: authorization, content-type
2. FastAPI 的 CORSMiddleware 核对白名单，全命中才返回 200 + Access-Control-Allow-* 响应头
3. 预检放行后，浏览器才真正发出业务请求 PATCH /api/v2/entries/123
```

在 `app/main.py` 按最小权限挂载官方中间件：

```python
# 配置 CORS 跨域白名单（按最小权限精确列出，不随便写 allow_origins=["*"] 或 allow_headers=["*"]）：
# - allow_origins：严格按「协议 + 主机 + 端口」匹配前端源
# - allow_methods：放行业务实际用到的 HTTP 方法（含预检必须核对的 PATCH/PUT/DELETE）
# - allow_headers：明确放行携带 JWT 的 Authorization 与 JSON 的 Content-Type
# - expose_headers：把 401 响应的 WWW-Authenticate 暴露给前端 JS 读取（否则浏览器会屏蔽）
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["WWW-Authenticate"],
)
```

### 坑 1：白名单只写了 `localhost`，忘了 `127.0.0.1`

在浏览器同源策略眼里，`http://localhost:5173` 和 `http://127.0.0.1:5173` 是两个完全不同的源。只要你在地址栏换了其中一个打开页面，CORS 就会直接拒绝，所以默认配置里把两个都放进白名单。

### 坑 2：漏配 `PATCH`/`DELETE` 或 `Authorization` 导致 `OPTIONS` 预检返回 `400`

发普通 `GET` 往往不会触发预检，一旦开始测登录后的接口（带 `Authorization` 头）或局部更新接口（`PATCH`），浏览器就会先发 `OPTIONS` 预检。只要 `allow_methods` 或 `allow_headers` 少配了一项，预检就会直接 `400` 拦截，真正的业务请求根本发不出去。

### 坑 3：前端收到 `401` 却读不到 `WWW-Authenticate` 响应头

跨域场景下，浏览器默认只允许前端 JS 通过 `response.headers.get(...)` 读取极少数安全响应头（如 `Content-Type`）。显式配了 `expose_headers=["WWW-Authenticate"]`，前端收到 `401` 时才能读到该头。

---

## 4. 30 秒速查 Q&A

### Q1：为什么 `DATABASE_ECHO = bool(os.getenv("DATABASE_ECHO", "false"))` 是经典大坑？

在 Python 里，任何非空字符串转 `bool` 都是 `True`，所以 `bool("false")` 结果是 `True`！解析环境变量布尔开关必须显式写成 `.lower() == "true"`。

### Q2：为什么测试里 `curl` 或 `TestClient` 调后端一直正常，换浏览器一调就报 CORS 错误？

CORS 是**浏览器的同源安全策略**，`curl` 和 `TestClient` 压根不执行跨域检查。要测 CORS，要么用真实浏览器，要么在测试里手工发带 `Origin` 和 `Access-Control-Request-Method` 头的 `OPTIONS` 请求。

### Q3：把大 `main.py` 拆成多个 `APIRouter` 文件后，路由 URL 会变化吗？

不会。只要每个子路由都配了 `prefix="/api/v2"` 并挂载到主 `app`，最终生成的路径与拆之前 100% 一致，跑一遍现有 `pytest` 套件就能验证零回归。
