# Memory v2 · 17：pytest 入门与第一个接口测试

最近更新：2026-11-30

这一步从零接触 `pytest`，先给现有的 `GET /api/v2/health` 写一个测试。
测试已亲手写出，修正请求路径后运行通过；TestClient 导入来源、请求流程与 pytest 调用机制已补讲。
学习者要求继续，本篇入门讲解收尾，接着进入 [18：测试库隔离与独立连接](18-测试库隔离与独立连接.md)。

| 要弄清的东西 | 在这一步做什么 |
|---|---|
| `pytest` | 找到测试函数、执行它、报告结果 |
| `assert` | 写出“实际结果应该满足什么条件” |
| `TestClient` | 把请求交给现有 FastAPI 应用处理 |

## 1. 把“看起来没问题”变成明确的检查

以前手动调用健康检查，会看到状态码 `200` 和响应体：

```json
{"status": "ok", "version": "v2"}
```

人工检查时，靠眼睛确认状态码和内容。自动化测试则把这两个要求写进代码，每次运行都按同一套条件判断。

Python 的 `assert` 用来检查一个条件：条件为真就继续，为假就抛出 `AssertionError`。

```python
actual_status = 200

assert actual_status == 200  # 条件成立，继续执行
assert actual_status == 201  # 条件不成立，在这一行抛出 AssertionError
```

这里的 `==` 是比较，不是赋值。`assert` 是 Python 关键字，无须导入。

`pytest` 执行测试函数时，会捕捉并报告断言失败，还会展示参与比较的值，帮助定位不一致。
如果函数正常执行结束，没有失败的断言或其他异常，这条测试就通过。

> **测试是否有用，取决于检查了什么。** 只打印响应，程序不会自动判断内容是否符合预期；只检查状态码，也发现不了响应体中的 `version` 被写错。

“检查更精确些”可以具体拆成两项：状态码检查 HTTP 层的结果，响应体检查接口返回的数据是否符合约定。
假设接口仍返回 `200`，但响应体误写成了 `{"status": "ok", "version": "v1"}`，第一条断言会通过，第二条会失败。

## 2. pytest 怎么找到测试

按默认命名规则，测试文件可以叫 `test_*.py` 或 `*_test.py`，普通测试函数名以 `test` 开头。
本项目采用官方入门示例的写法：文件名用 `test_主题.py`，函数名用 `test_行为()`，都保留下划线分隔。

这一步准备创建的结构是：

```text
memory-sqlalchemy/
├── app/
│   └── main.py
├── tests/
│   └── test_health.py
└── pyproject.toml
```

不需要自己调用 `test_health()`。运行 `pytest` 后，它会收集并执行符合规则的函数。

### def 只定义函数，pytest 负责调用

`def test_health():` 创建了一个函数对象，并把它绑定到名字 `test_health`，此时还没有执行缩进的函数体。
`test_` 这个名字约定也不会让 Python 自动执行函数。

运行 `pytest` 时，执行器会导入测试模块，找到符合规则的函数，再调用它们。
函数在 Python 中也是可以传递的对象，执行器拿到它以后，同样可以用括号调用。

对当前无参数的测试函数，可以把执行过程理解成：

```text
运行 pytest，指定 tests/test_health.py
  → 导入测试模块，执行顶层 import，创建 test_health 函数
  → 收集这个符合命名规则的函数
  → pytest 调用 test_health()
      → 创建 TestClient，发起请求
      → FastAPI 按路由调用 check_health()，生成响应
      → 执行两条 assert
  → 根据执行结果报告 PASSED 或 FAILED
```

本机 pytest 的 `_pytest.python.pytest_pyfunc_call` 中，确实有 `testfunction(**testargs)` 这个调用。
当前 `test_health` 没有参数，理解成 `test_health()` 就够了，暂时不用展开后续带参数的用法。

所以，“测试文件里没有写调用”与“函数没有被调用”是两回事。这里的调用者是 pytest。
它依据执行过程中是否发生断言失败或其他异常报告结果，不要求测试函数返回 `True` 或 `False`。

这与之前的路由函数类似：你定义了 `check_health` 并用 `@app.get(...)` 注册它，之后由 FastAPI 在匹配到请求时调用。
当前有两个调用关系：pytest 调用测试函数，FastAPI 调用路由处理函数。

### 只观察找到的测试，暂不执行函数体

在子项目根目录运行：

```bash
uv run pytest tests/test_health.py --collect-only -q
```

`--collect-only` 表示只收集测试，不运行测试函数体。当前文件的关键输出是：

```text
tests/test_health.py::test_health
1 test collected
```

`::` 左边是文件，右边是函数名。它展示了 pytest 收集到了哪个测试。
收集仍会导入测试模块，执行顶层代码，因此“只收集”也不代表完全不执行 Python 代码。

当前函数里虽然有两条 `assert`，但它们属于同一个测试函数，所以执行成功后报告的是 `1 passed`。

项目现有的 `pyproject.toml` 已经配置了：

```toml
[dependency-groups]
dev = [
    "pytest>=9.0.0",
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

| 配置 | 含义 |
|---|---|
| `[dependency-groups].dev` | 开发依赖组，包含 `pytest` |
| `pytest>=9.0.0` | 允许安装的版本下限；实际锁定版本见 `uv.lock` |
| `pythonpath = ["."]` | 把项目根目录加入模块搜索路径，方便导入 `app.main` |
| `testpaths = ["tests"]` | 未指定测试路径、从项目根目录运行时，从 `tests` 收集测试 |

以上配置已经存在，本步直接使用。

## 3. 用 TestClient 把请求交给应用

### 为什么从 fastapi.testclient 导入

```python
from fastapi.testclient import TestClient
```

| 名字 | 在这句代码中的含义 |
|---|---|
| `fastapi` | 安装的 FastAPI 包 |
| `testclient` | 这个包提供的模块 |
| `TestClient` | 从模块中导入的测试客户端类 |

这句代码只是取得类，尚未创建客户端或发送请求。
类名采用大写开头的写法；后面的 `TestClient(app)` 才是创建实例。

FastAPI 基于 Starlette 构建，并把 Starlette 的测试客户端提供在自己的导入入口下。
当前安装的 `fastapi/testclient.py` 源码是：

```python
from starlette.testclient import TestClient as TestClient  # noqa
```

因此，也可以写 `from starlette.testclient import TestClient`，导入的是同一个类对象。
FastAPI 官方教程采用前一种入口，当前项目跟随这个写法即可。

当前版本的 FastAPI 包顶层没有导出 `TestClient`，所以不能直接改写为 `from fastapi import TestClient`。
Python 包可以选择在顶层公开哪些名字，不会自动公开所有子模块中的类。

### 请求怎样进入 FastAPI

手动测试通常是客户端通过网络访问 Uvicorn，再由 Uvicorn 把请求交给 FastAPI。
`TestClient(app)` 则在当前 Python 进程内把请求交给传入的应用，无须另开 Uvicorn 或监听本地端口。

它通过 ASGI 接口与应用交互。ASGI 是 Python Web 服务端与应用之间的一种通信约定，测试客户端据此把请求信息交给应用，再取得应用生成的响应。
你仍然使用 HTTP 方法、路径、状态码与响应体来编写测试。

```text
测试函数
  → TestClient 发起 GET 请求
  → FastAPI 匹配路由、校验请求、执行处理函数
  → 生成 HTTP 响应
  → 测试函数用 assert 检查响应
```

因此，测试调用的是应用的请求处理链路。假如路径写错，会得到对应的路由响应；请求参数不合法，也会经过应用现有的校验处理。

> **TestClient 不会自动隔离数据库。** 注册、创建标签等路由仍会执行真实业务代码。完成测试库隔离前，这一步只调用已经确认不查库的健康检查。

当前的健康检查没有 `get_db` 依赖，也没有数据库查询；当前应用没有额外的启动处理逻辑。
但导入 `app.main` 会连带导入数据库与认证模块，因此本地 `.env` 中已有的 `DATABASE_URL` 和 `SECRET_KEY` 仍须存在。

这里只检查应用能否按约定响应，不能据此判断数据库是否可用。

## 4. 亲手写第一个测试

在 `memory-sqlalchemy/` 下亲手新建 `tests/`，再创建 `tests/test_health.py`。
导入的是现有应用对象，不另建一份应用。

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health():
    """检查健康接口的状态码和响应内容。"""
    with TestClient(app) as client:
        # 1. 向现有应用发起健康检查请求
        response = client.get("/api/v2/health")

        # 2. 检查 HTTP 状态码与响应体
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "version": "v2"}
```

### `from app.main import app`

前面的 `app` 是目录包名，`main` 是模块名，最后的 `app` 是 `main.py` 中已有的 `FastAPI` 实例。
测试发出的请求交给这份应用处理。

### `with TestClient(app) as client`

这里可以分开看成三件事：`TestClient` 是类，`TestClient(app)` 创建实例，`client` 是在代码块里使用这个实例的变量名。
传入的 `app` 决定请求交给哪一份应用；之后的 URL 路径决定调用这份应用的哪个接口。

用 `with` 管理客户端的进入和退出。
这也会运行应用配置的启动与关闭生命周期逻辑；当前应用尚未添加这类逻辑。

它和之前 `with SessionLocal() as db:` 的共同点是：资源有明确的使用范围，离开代码块时执行退出处理。

### `client.get("/api/v2/health")`

执行这一行才会发起本次 GET 请求。客户端把方法和路径交给现有应用处理，等到取得响应后，才继续执行下一行。
这也是当前测试可以用普通 `def`、无须给 `client.get(...)` 加 `await` 的原因：TestClient 提供的是同步调用接口。

不同 HTTP 方法有对应的 `.get()`、`.post()`、`.patch()`、`.delete()` 等方法。
当前只调用健康检查；涉及写库的业务测试，等测试库隔离完成后再写。

### `response.status_code` 与 `response.json()`

`status_code` 是 HTTP 状态码；`json()` 把响应体中的 JSON 解析成 Python 对象，这里得到一个字典。
第二条断言比较的是两个字典的内容，不依赖 JSON 文本的空格或键的排列顺序。

两条断言检查不同要求。如果第一条失败，这个函数会在该处停止，第二条不会继续执行。

### 为什么没有 `import pytest`

这份测试只用到了普通 Python 函数、`assert` 和 `TestClient`。
运行时由 `pytest` 命令负责收集和执行；当前代码没有调用 `pytest` 模块提供的其他功能，因此无须导入它。

## 5. 运行，并读懂这次真实出现的失败

先进入子项目根目录：

```bash
cd /Users/mikmyp/Documents/code-projects/python-exercise/fastapi-exercise/backend/memory-sqlalchemy
```

只运行这一个测试文件：

```bash
uv run pytest tests/test_health.py -q
```

`uv run` 使用项目环境执行命令；`tests/test_health.py` 指定本次运行的文件；`-q` 减少输出。
写对后，预期看到 `1 passed`，耗时因机器而异。

首次运行时，请求路径写成了 v1，但导入的是 v2 应用。现有应用注册的路径是 `/api/v2/health`，所以这次请求得到 `404`：

```python
# ❌ 当前 v2 应用没有这个健康检查路径
response = client.get("/api/v1/health")

# ✅ 与应用实际注册的路由一致
response = client.get("/api/v2/health")
```

当时的失败信息是：

```text
assert 404 == 200
```

左边是接口实际返回的值，右边是测试写下的预期。测试已执行到第一条断言，发现状态码不一致后停止，第二条响应体断言尚未执行。

这里应修正请求路径，保留健康检查应返回 `200` 的要求。若把断言改成接受 `404`，就变成了验证“这个路径不存在”，偏离了当前测试目的。

学习者修正路径后，重新运行这个测试文件，实际得到：

```text
1 passed
```

本轮核验禁止了数据库连接，健康检查仍通过。这个结果确认了当前测试能检查状态码和响应体，数据库隔离与其他业务接口测试仍留在后续。

## 官方资料

- [pytest：第一个测试与断言失败](https://docs.pytest.org/en/stable/getting-started.html)
- [pytest：测试发现规则](https://docs.pytest.org/en/stable/explanation/goodpractices.html#conventions-for-python-test-discovery)
- [pytest：运行指定测试与只收集测试](https://docs.pytest.org/en/stable/how-to/usage.html)
- [pytest：配置项参考](https://docs.pytest.org/en/stable/reference/reference.html)
- [Python：定义函数](https://docs.python.org/3/tutorial/controlflow.html#defining-functions)
- [Python：assert 语句](https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement)
- [FastAPI：使用 TestClient 测试应用](https://fastapi.tiangolo.com/tutorial/testing/)
- [Starlette：TestClient 与生命周期](https://starlette.dev/testclient/)
- [uv：在项目环境中运行命令](https://docs.astral.sh/uv/guides/projects/#running-commands)
