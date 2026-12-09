# Memory v2 · 17：pytest 入门与第一个接口测试

最近更新：2026-12-09

前 16 篇已经把 15 个核心业务接口全部跑通，但如果每次改代码都要手工敲十几条 `curl` 验证，不仅耗时，也很容易漏掉边界。

这一步从最轻的起点引入自动化测试：先不碰数据库，只用 `pytest` 和 `TestClient` 给 `GET /api/v2/health` 写下第一条可重复运行的接口测试。

---

## 1. `pytest` 是怎么找到并运行测试的？

你不需要在文件末尾手动写 `test_health()` 去调用，也不像 JS 的 Vitest/Jest 那样写 `describe(...)` / `it(...)` / `expect(...).toBe(...)`。

在 `pytest` 里，只要满足两条默认命名约定，它就会自动发现并执行测试函数，断言也直接写原生 Python 的 `assert`：

- 文件名以 `test_` 开头（如 `tests/test_health.py`）；
- 函数名以 `test_` 开头（如 `def test_health():`）。

项目根目录的 [pyproject.toml](../pyproject.toml) 已经配好了测试入口：

```toml
[dependency-groups]
dev = [
    "pytest>=9.0.0",
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

- `pythonpath = ["."]`：把 `memory-sqlalchemy/` 加入 Python 模块搜索路径，测试里才能直接写 `from app.main import app`（否则会报 `ModuleNotFoundError: No module named 'app'`）。
- `testpaths = ["tests"]`：让直接执行 `uv run pytest` 时默认只扫描 `tests/` 目录，不必每次手敲目录路径。

想先确认 `pytest` 能不能收集到新写的用例（只扫描、不执行函数体），可以跑：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv run pytest tests/test_health.py --collect-only -q
```

---

## 2. `TestClient`：不用启动 Uvicorn 也能测 FastAPI

FastAPI 底层基于 Starlette，它把 `TestClient` 放在了 `fastapi.testclient` 模块里：

```python
from fastapi.testclient import TestClient
```

可以把它类比成 Node.js 里的 `supertest(app)`：它不会真的去监听 `8002` 端口，也不会走本地网卡，而是通过 **ASGI 协议**在当前 Python 进程内直接调用 FastAPI 应用。

请求链路走的是完整真实路径：

```text
client.get("/api/v2/health")
  ──▶ FastAPI 路由匹配 ──▶ 依赖注入 / Pydantic 校验 ──▶ 路由函数执行 ──▶ 序列化响应返回
```

使用上有三个省心点：

- 路由匹配、Pydantic 校验、全局异常处理器和响应序列化全都照常执行；
- 对外提供 `.get()`、`.post()`、`.patch()`、`.delete()` 等同步方法，测试函数写普通 `def` 即可；
- 配合 `with TestClient(app) as client:` 可以确保应用启动与关闭生命周期钩子（lifespan）正常触发。

> **`TestClient` 不会自动隔离数据库。** 只要被测路由挂了 `Depends(get_db)`，请求就会真的写进数据库。在做好测试库隔离前，第一步只测不碰库的健康检查接口。

---

## 3. 编写第一个接口测试（[tests/test_health.py](../tests/test_health.py)）

```python
from app.main import app
from fastapi.testclient import TestClient


def test_health():
    """检查健康接口的状态码和响应内容。"""
    # 1. 用 with 上下文管理器创建进程内客户端：
    #    进入时触发应用启动生命周期，退出时释放底层连接资源（不监听真实端口，也不需要提前起 uvicorn）
    with TestClient(app) as client:
        # 2. 按完整路由路径发起 GET 请求（别漏掉前缀 /api/v2，否则路由匹配不到直接返 404）
        response = client.get("/api/v2/health")

        # 3. 直接用原生 assert 核对状态码与反序列化后的 JSON 字典；
        #    pytest 会在失败时自动重写断言，把左右两边的实际值完整打印出来方便定位
        assert response.status_code == 200

        assert response.json() == {"status": "ok", "version": "v2"}
```

运行测试：

```bash
uv run pytest tests/test_health.py -v
```

### 实战小坑：请求路径漏写前缀 `/api/v2`

写第一条测试时很容易顺手把路径写成短路径：

```python
# ❌ 漏掉统一前缀 /api/v2，FastAPI 路由表里根本没有 /health，直接返回 404
response = client.get("/health")

# ✅ 与 app/main.py 注册的完整路径保持一致
response = client.get("/api/v2/health")
```

运行失败时，`pytest` 会直接展开断言两边的实际值（`assert 404 == 200`），顺着状态码 `404` 核对路径前缀就能一眼定位，不需要手写 `print`。

---

## 4. 30 秒速查 Q&A

### Q1：执行 `uv run pytest` 报 `ModuleNotFoundError: No module named 'app'` 怎么办？

检查 `pyproject.toml` 的 `[tool.pytest.ini_options]` 是否配了 `pythonpath = ["."]`，并确认命令是在 `memory-sqlalchemy/` 项目根目录下执行的。

### Q2：用 `TestClient` 跑测试前，需要先在另一个终端启动 `uvicorn` 吗？

不需要。`TestClient(app)` 通过 ASGI 直接在当前进程内调用 FastAPI 应用，不占用端口；即使你本地开着旧版 `uvicorn`，它测的也是当前磁盘上的最新代码。

### Q3：为什么测试文件里写 `def test_health():`，而没写 `async def`？

`TestClient` 对外暴露的是同步调用接口（底层自己帮我们驱动 ASGI 事件循环），日常接口测试直接写普通 `def` 最简洁。
