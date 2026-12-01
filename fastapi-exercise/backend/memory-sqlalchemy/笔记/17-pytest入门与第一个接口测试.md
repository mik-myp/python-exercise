# Memory v2 · 17：pytest 入门与第一个接口测试

最近更新：2026-12-01

全部 15 个业务接口都已经跑通，但靠手工 `curl` 每次回归既费时又容易漏边界。从这一篇开始引入 `pytest`，先给不查库的 `GET /api/v2/health` 写下第一个自动化测试。

| 核心角色 | 在这一步做什么 |
|---|---|
| `pytest` | 自动发现测试文件与函数、依次执行并报告结果 |
| `assert` | 把“应该返回什么”写成可执行检查，失败即抛 `AssertionError` |
| `TestClient` | 在当前 Python 进程内直接调用 FastAPI 应用，无须另起 Uvicorn |

---

## 1. `pytest` 怎么找到并执行测试？

不需要在文件末尾自己写 `test_health()` 去调用。按 `pytest` 默认规则，只要文件名为 `test_*.py`（或 `*_test.py`）、函数名以 `test_` 开头，运行 `pytest` 时它会自动导入模块、收集函数并替你执行：

```text
运行 uv run pytest tests/test_health.py
  ──► 导入测试模块，执行顶层 import，定义 test_health 函数
  ──► 收集所有以 test_ 开头的函数
  ──► pytest 调用 test_health()
        ├── TestClient 通过 ASGI 把请求交给 FastAPI
        ├── FastAPI 路由匹配并执行 check_health()，返回响应
        └── 逐条执行 assert 检查状态码和响应体
  ──► 全无异常则报告 PASSED，任一断言失败或抛异常则报告 FAILED
```

这和 FastAPI 路由的运行方式很像：你只负责 `def` 定义函数，调用权交给框架。

### 现有 `pyproject.toml` 配置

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

| 配置项 | 作用 |
|---|---|
| `pythonpath = ["."]` | 把 `memory-sqlalchemy/` 加入模块搜索路径，测试里能直接 `from app.main import app` |
| `testpaths = ["tests"]` | 不传路径运行 `pytest` 时，默认从 `tests/` 目录收集用例 |

### 只查看收集结果，不运行测试体

如果想先确认 `pytest` 能不能认出新写的测试，可以加上 `--collect-only`：

```bash
uv run pytest tests/test_health.py --collect-only -q
```

输出会显示 `tests/test_health.py::test_health`（`::` 左边是文件路径，右边是函数名）。注意“只收集”依然会导入模块并执行顶层代码，只是不执行函数体。

---

## 2. `TestClient` 的由来与进程内调用

```python
from fastapi.testclient import TestClient
```

FastAPI 底层基于 Starlette，它直接把 `starlette.testclient.TestClient` 重新导出在 `fastapi.testclient` 模块里（顶层 `fastapi` 包没有直接导出它，所以不能写成 `from fastapi import TestClient`）。

和手工测试不同，`TestClient(app)` 不会去监听本地端口，也不会走真实网卡，而是直接通过 **ASGI 协议**在当前进程内把 HTTP 请求交给 `app` 处理：

- 路由匹配、Pydantic 校验、异常处理器与响应序列化全部照常执行；
- 对外提供 `.get()`、`.post()`、`.patch()`、`.delete()` 等同步方法，测试函数写普通 `def` 即可；
- 用 `with TestClient(app) as client:` 管理上下文，确保应用启动/关闭生命周期正常触发。

> **`TestClient` 不会自动隔离数据库。** 只要路由带了 `Depends(get_db)`，请求就会执行真实数据库操作。在完成测试库隔离前，这一步只测不查库的 `/api/v2/health`。

---

## 3. 第一个接口测试（[tests/test_health.py](../tests/test_health.py)）

```python
from app.main import app
from fastapi.testclient import TestClient


def test_health():
    """检查健康接口的状态码和响应内容"""
    with TestClient(app) as client:
        response = client.get("/api/v2/health")

        assert response.status_code == 200

        assert response.json() == {"status": "ok", "version": "v2"}
```

### ① 为什么文件里没有 `import pytest`？

这份测试只用到了普通函数、`assert` 关键字和 `TestClient`，还没用到 `fixture`、`parametrize` 等模块功能。运行时由 `pytest` 命令驱动收集和执行，代码里无须导入它。

### ② 为什么状态码和响应体两条 `assert` 都要写？

状态码只验证 HTTP 层，响应体才验证业务契约。如果接口误返回了 `{"status": "ok", "version": "v1"}`，只查 `status_code == 200` 会直接漏报。

`response.json()` 会把 JSON 文本解析成 Python 字典，`==` 只比键值内容，不依赖 JSON 空格或键顺序。

### ③ 不查库的健康检查为什么仍依赖 `.env`？

虽然 `/api/v2/health` 本身没有 `Depends(get_db)`，但 `from app.main import app` 会连带导入数据库和认证模块，触发顶层配置读取，因此本地 `.env` 里仍须具备基本配置。

---

## 4. 运行与真实踩坑：路径写错触发 `404`

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录运行：

```bash
uv run pytest tests/test_health.py -q
```

### 踩坑记录：误把请求路径写成 v1

```python
# ❌ 导入的是 v2 应用，但请求路径沿用了 v1，路由匹配不到返回 404
response = client.get("/api/v1/health")

# ✅ 与 v2 应用实际注册的路径一致
response = client.get("/api/v2/health")
```

写错路径时，`pytest` 立刻在第一条断言停下并给出直白对比：

```text
assert 404 == 200
```

左边是接口实际返回，右边是测试预期；第一条断言失败后函数立刻终止，第二条不会继续执行。

> **断言失败时，先看预期和实际谁错了，不要顺手改断言去迎合错误结果。** 如果把 `== 200` 改成 `== 404`，测试虽然绿了，却偏离了“验证健康检查正常返回”的目标。

修正路径后重新运行，输出 `1 passed`。接下来要解决的核心问题是：**怎么让写库测试连向独立测试库，绝不污染开发库**。
