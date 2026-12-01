# Memory v2 · 23：轻量路由拆分、统一配置与 CORS 配置

最近更新：2026-12-01

有了上一篇搭好的自动化测试网，就可以放心地做 Step 8b 的工程整理了。这一篇只解决三个已经切身感受到的痛点：

| 当前痛点 | 这一步怎么改 |
|---|---|
| 15 个路由全挤在 `app/main.py`（700 多行），改一个接口要翻半天 | 用 `APIRouter` 按业务域拆成 `auth.py`、`tags.py`、`entries.py` |
| `load_dotenv()` 散落在 `db.py`、`security.py` 里，且 `echo=True` 一直刷屏 | 抽出 [app/config.py](../app/config.py) 统一读环境变量，默认关闭 SQL 日志 |
| 浏览器前端连真实后端会被同源策略拦截 | 在 [app/main.py](../app/main.py) 按最小必要原则配置 `CORSMiddleware` |

---

## 1. 统一配置入口（[app/config.py](../app/config.py)）

先前 `app/db.py` 和 `app/security.py` 各自调了一遍 `load_dotenv(...)`。联调前还需要新增 `DATABASE_ECHO` 和 `CORS_ORIGINS` 两个配置，继续散着写只会越来越乱。

把所有环境变量读取统一收敛到 `app/config.py`：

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

### ① 为什么 `DATABASE_URL` 立刻报错，而 `SECRET_KEY` 留给 `security.py` 校验？

看下面两种使用场景：

```text
跑 Alembic 迁移 ──► 导入 app.db ──► 导入 app.config（只用 DATABASE_URL，不导入 security.py）
启动 Web 服务   ──► 导入 app.main ──► 导入 app.security（此时才强校验 SECRET_KEY）
```

如果在 `config.py` 里就强校验 `SECRET_KEY`，那么在只需要操作数据库的迁移环境或脚本里（可能根本没配 JWT 密钥），连 `alembic upgrade head` 都会被挡住。把校验放在真正消费它的 `security.py` 里，依赖更干净。

### ② 为什么把 `DATABASE_ECHO` 默认改为 `false`？

开发早期开 `echo=True` 很方便观察 SQLAlchemy 生成的 SQL，但接口成型后再一直开着会有两个问题：

- 终端日志疯狂刷屏，关键报错会被淹没；
- `echo=True` 会把 SQL 参数（包括用户数据）原样打到标准输出，存在敏感信息泄漏风险。

所以 [app/db.py](../app/db.py) 改为读取 `DATABASE_ECHO`，日常默认关闭，需要排查某条查询时在 `.env` 或命令行临时设 `DATABASE_ECHO=true` 即可。

---

## 2. 用 `APIRouter` 拆出 3 个路由模块

整理前，15 个业务路由连同健康检查、422 异常处理器全堆在 [app/main.py](../app/main.py) 里，光顶部导入就有 40 行。

### 为什么只拆 `routers/`，不急着建 `services/`？

目前每条接口的逻辑都比较直白（校验 → 查库/写库 → 拼响应），没有跨路由复用的复杂领域编排。现在硬拆一层 `services/` 只会造出一堆“透传参数的空壳函数”，徒增跳转成本——等 Stage 2～3 出现 LLM 调用、分块检索等多步骤复用逻辑时，再按痛点自然抽 `services/`。

### 拆完后的模块结构

```text
app/
├── config.py          # 统一环境变量读取
├── db.py              # Engine、SessionLocal、Base 与 NAMING_CONVENTION
├── models.py          # 5 张 ORM 模型
├── schemas.py         # 请求校验与公开响应模型
├── security.py        # 密码哈希、JWT 签发验签与认证辅助
├── deps.py            # get_db 与 get_current_user 依赖链
├── routers/
│   ├── auth.py        # /auth/register、/auth/login、/users/me
│   ├── tags.py        # /tags CRUD
│   └── entries.py     # /entries CRUD、列表查询与标签关联
└── main.py            # 纯装配入口：FastAPI 实例、CORS、422 脱敏、健康检查、路由挂载
```

### 从 `@app.post` 迁移到 `APIRouter`

在各个路由模块里（以 [app/routers/auth.py](../app/routers/auth.py) 为例），把共享前缀 `/api/v2` 收进 `APIRouter`：

```python
# ❌ 拆分前：所有路由直接绑在全局 app 上，都得挤在 main.py 里
@app.post("/api/v2/auth/register", response_model=UserPublic, status_code=201)
def register(...):
    ...
```

```python
# ✅ 拆分后：子模块创建独立 router，统一挂前缀与 OpenAPI 分组标签
router = APIRouter(prefix="/api/v2", tags=["auth"])


@router.post(
    "/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(...):
    ...
```

搬迁完 3 个路由模块后，[app/main.py](../app/main.py) 瘦身成 48 行的纯装配入口：

```python
from typing import Annotated

from fastapi import FastAPI, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.routers import auth, entries, tags
from app.schemas import NoQuery

app = FastAPI(title="Memory v2")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["WWW-Authenticate"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """返回校验错误，但不回显被拒绝的输入值。"""
    # 只保留位置、原因与类型，剥离 input 防止把密码原文写进 422 响应
    sanitized_errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse({"detail": sanitized_errors}, status_code=422)


@app.get(
    "/api/v2/health",
    status_code=status.HTTP_200_OK,
)
def check_health(
    query: Annotated[NoQuery, Query()],
):
    """健康检查：确认应用可正常响应，不耦合数据库查询。"""
    return {"status": "ok", "version": "v2"}


app.include_router(auth.router)
app.include_router(tags.router)
app.include_router(entries.router)
```

拆完立刻跑一遍 `uv run pytest -q`——如果 URL 拼接错漏了斜杠、漏挂了某个 router，自动化测试会当场报红。

---

## 3. 浏览器 CORS 机制与精确配置

本地联调时，前端运行在 `http://localhost:5173`，后端运行在 `http://127.0.0.1:8002`。协议虽然都是 `http`，但主机和端口都不同，属于跨域请求。

而且前端请求带有 `Content-Type: application/json` 和 `Authorization: Bearer ...`，浏览器不会直接发 `POST`/`PATCH`/`PUT`/`DELETE`，而是先发一个 `OPTIONS` 预检请求询问后端“允不允许这个源、这个方法和这些请求头”。

### `CORSMiddleware` 4 个参数逐项说明

| 参数 | 当前配置 | 为什么这样配 |
|---|---|---|
| `allow_origins` | `CORS_ORIGINS` 白名单 | 精确限定本地前端源，不用宽松通配符 `*` |
| `allow_methods` | `["GET", "POST", "PATCH", "PUT", "DELETE"]` | 只开放业务实际用到的 5 种方法 |
| `allow_headers` | `["Authorization", "Content-Type"]` | 前端走 Bearer 头与 JSON，不用 Cookie 登录，所以不开启 `allow_credentials=True` |
| `expose_headers` | `["WWW-Authenticate"]` | 默认浏览器 JS 只能读少数安全响应头；显式暴露后，前端可读取 `401` 的 Bearer 挑战头 |

### 坑 1：`localhost:5173` 与 `127.0.0.1:5173` 是两个不同的源

浏览器判断同源严格比对 **协议 + 主机名 + 端口** 字符串，不做 DNS 等价换算。即使两者都指向本机回环地址，只要允许列表里漏了一个，从另一个地址打开前端就会报 CORS 错误。

如果本地 `5173` 端口被占、Vite 自动切到了 `5174`，后端也不会自动放行，需要把它补进 `.env` 的 `CORS_ORIGINS`（逗号分隔）并重启后端。

### 坑 2：`401` / `404` / `422` 错误响应同样必须带 CORS 头

很多人以为只要 `200` 响应带了 `Access-Control-Allow-Origin` 就够了。实际上，如果后端在报错时没把响应经过 CORS 中间件，浏览器会直接拦下这份错误响应，前端 JS 连状态码 `401` 或 `{"detail": "..."}` 都拿不到，只能统一弹“网络异常”。

> **核心排查口诀**：浏览器控制台报 CORS 错误时，先确认是不是请求源/端口写错，再检查后端是不是抛出了未捕获的 `500` 异常导致响应没带上 CORS 头。

---

## 4. 把 CORS 契约写进自动化测试（[tests/test_http_contract.py](../tests/test_http_contract.py)）

不用每次改配置都开浏览器点一遍，直接用 `TestClient` 模拟浏览器的 `Origin` 头和 `OPTIONS` 预检请求：

```python
@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_cors_preflight_allows_frontend_and_bearer(client, origin):
    """CORS 预检允许本地前端两个源携带 JSON 与 Bearer 请求头发起 PATCH 等请求。"""
    response = client.options(
        "/api/v2/entries",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "PATCH" in response.headers["access-control-allow-methods"]


@pytest.mark.parametrize(
    "path,expected_status",
    [
        ("/health", 200),
        ("/users/me", 401),
        ("/health?unknown=1", 422),
        ("/missing", 404),
    ],
)
def test_cors_present_on_success_and_errors(client, path, expected_status):
    """成功响应以及 401/404/422 错误响应都必须带 CORS 头，否则浏览器会吞掉业务错误。"""
    response = client.get(
        f"/api/v2{path}",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == expected_status
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
```

路由、配置和跨域全部就绪后，下一步把真实前端和后端接起来跑完整链路，看看真实浏览器里会撞出哪些单测发现不了的坑。
