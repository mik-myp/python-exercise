# Memory v2 · 17：pytest 入门与第一个接口测试

最近更新：2026-12-03

前 16 篇已经把 15 个核心业务接口全部跑通，但如果每次改代码都要手工敲十几条 `curl` 验证，不仅耗时，也很容易漏掉边界。

这一步从最轻的起点引入自动化测试：先不碰数据库，只用 `pytest` 和 `TestClient` 给 `GET /api/v2/health` 写下第一条可重复运行的接口测试。

---

## 1. `pytest` 是怎么找到并运行测试的？

你不需要在文件末尾手动写 `test_health()` 去调用。只要满足两条默认约定，`pytest` 就会自动发现并执行它们：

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

- `pythonpath = ["."]` 把 `memory-sqlalchemy/` 加入导入路径，测试里才能直接写 `from app.main import app`；
- `testpaths = ["tests"]` 让直接执行 `uv run pytest` 时默认扫描 `tests/` 目录。

想先确认 `pytest` 能不能收集到新写的用例（不执行函数体），可以跑：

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

和手工发请求不同，`TestClient(app)` 不会去监听本地端口，也不会走真实网卡，而是通过 **ASGI 协议**在当前 Python 进程内直接调用 FastAPI 应用：

- 路由匹配、Pydantic 校验、异常处理器和响应序列化全都照常执行；
- 对外提供 `.get()`、`.post()`、`.patch()`、`.delete()` 等同步方法，测试函数写普通 `def` 即可；
- 配合 `with TestClient(app) as client:` 可以确保应用生命周期钩子正常触发和关闭。

> **`TestClient` 不会自动隔离数据库。** 只要被测路由挂了 `Depends(get_db)`，请求就会真的写进数据库。在做好测试库隔离前，第一步只测不碰库的健康检查接口。

---

## 3. 编写第一个接口测试（[tests/test_health.py](../tests/test_health.py)）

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

运行测试：

```bash
uv run pytest tests/test_health.py -v
```

### 一个经典笔误：路径漏写前缀 `/api/v2`

如果把路径误写成 `client.get("/health")`，`TestClient` 会真实走一遍路由匹配并返回 `404`。`pytest` 会在报错时直接把 `assert 404 == 200` 左右两边的值打印出来，顺着路径前缀一眼就能定位。
