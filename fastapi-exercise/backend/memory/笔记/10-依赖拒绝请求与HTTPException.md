# Memory 内存版 10：依赖拒绝请求与 HTTPException

最近更新：2026-11-20

承接[依赖读取请求头](09-依赖读取请求头.md)。此前缺少头时，依赖返回 `None`，路由仍然执行并返回 200。对于需要认证的接口，缺少凭证时应按[共同契约](../../API.md#2-认证与隔离)返回 401，路由不再处理业务。本篇只新增这一种控制流程：依赖抛出 HTTP 异常，FastAPI 返回错误响应。

必要前置是 `Header` 的请求头输入、`Depends` 的返回值传递，以及配置练习中用过的 `raise`。本篇仍不拆分 Bearer、不验证 JWT、不查询用户；随后把这些步骤接入依赖。

## 返回 `None` 后，路由为什么还会执行？

`return None` 仍是一次正常返回，FastAPI 会把 `None` 传给路由。上一练习的路由于是能执行 `authorization is not None`，计算出 JSON 中的 `false`；框架并不把这个值自动解释为认证失败。

若需要在路由处理业务前拒绝，就要让依赖的正常调用路径中断。`raise` 抛出异常，异常沿调用栈交给 FastAPI 处理，路由不会先收到一个“错误值”再继续。下面只改变这条控制流程。

## `HTTPException` 怎样变成 HTTP 错误响应？

`HTTPException` 从 `fastapi` 导入，是携带状态码、正文说明和可选响应头的异常。默认情况下，FastAPI 捕获它并生成错误响应；应用代码只需要在判断出错误的位置抛出它，不需要手动构造 `Response`。

下面先用普通的请求头示例观察机制。使用 Memory v1 锁定的 Python 3.13 与 FastAPI 0.143.0 环境，可保存为 `practice/required_header_demo.py`。

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()


def get_required_word(
    x_study_word: Annotated[str | None, Header()] = None,
) -> str:
    print("1：进入依赖", flush=True)
    if x_study_word is None:
        raise HTTPException(status_code=400, detail="缺少 X-Study-Word 请求头")
    print("2：依赖正常返回", flush=True)
    return x_study_word


@app.get("/demo/required-message")
def read_message(word: Annotated[str, Depends(get_required_word)]):
    print("3：执行路由", flush=True)
    return {"message": f"你好，{word}"}
```

本例的 `status_code=400` 指定错误状态码，`detail` 指定错误说明。这里仍用 `Header()` 参数的 `= None` 接收缺少头，才能进入自定义判断分支；若把头声明为必填，缺少时会先由请求参数校验处理，默认得到 422，不会执行这段依赖逻辑。选择“允许进入函数再决定”还是“由框架先判定缺失”，会影响错误状态和错误正文。

在 Memory v1 目录[启动演示](../README.md#运行演示应用)。

```sh
uv run --frozen --no-sync python -m uvicorn required_header_demo:app --app-dir practice --host 127.0.0.1 --port 8001
```

先携带 `X-Study-Word` 请求。

```sh
curl -i -H 'X-Study-Word: FastAPI' http://127.0.0.1:8001/demo/required-message
```

得到 200 和 `{"message":"你好，FastAPI"}`，终端依次显示三句说明。头存在，依赖正常返回，路由取得字符串后执行。

再不带头请求：

```sh
curl -i http://127.0.0.1:8001/demo/required-message
```

得到 400 和 `{"detail":"缺少 X-Study-Word 请求头"}`。把两次请求的日志对齐，就能定位中断处：

| 输入 | 执行到的日志 | 接下来发生什么 |
|---|---|---|
| 携带头 | 1 → 2 → 3 | 依赖返回字符串，路由生成问候语 |
| 缺少头 | 只有 1 | 依赖抛异常，框架生成 400，路由不执行 |

`-> str` 描述正常返回值，不描述异常分支。错误正文中的 `detail` 是框架读取异常属性后生成的，不能因为它是字符串就说依赖“返回了错误字符串”。这次请求结束不代表服务退出，应用仍能接收下一次请求。

## 为什么是 `raise`，而不是 `return` 错误信息？

决定控制流的是 `raise` 或 `return`，不是被创建的对象长得像不像错误：

| 依赖里的写法 | 对依赖系统的意义 |
|---|---|
| `return {"detail": "缺少请求头"}` | 正常返回字典，继续交给路由 |
| `return HTTPException(...)` | 正常返回一个异常对象，没有抛出它 |
| `raise HTTPException(...)` | 中断正常路径，由框架生成错误响应 |

前两种都按[实际返回值传递](08-依赖返回值与路由参数.md#参数类型会自动转换依赖的返回值吗)；即使路由注解为 `str`，也不会把它们自动变成应当抛出的 HTTP 异常。

## Memory 的 401 还需要什么？

缺少认证凭证时，Memory 使用 401，并附带响应头 `WWW-Authenticate: Bearer`。`HTTPException` 的 `headers` 参数可以为错误响应添加头：

```python
raise HTTPException(
    status_code=401,
    detail="需要认证",
    headers={"WWW-Authenticate": "Bearer"},
)
```

这是依赖判断认证失败时使用的片段，需要先导入 `HTTPException`。按本项目默认异常处理，客户端会收到状态码 401、正文 `{"detail":"需要认证"}`，以及响应头 `WWW-Authenticate: Bearer`。状态码和响应头分别来自异常对象的不同字段。

`Authorization` 是客户端提交凭证的请求头，`WWW-Authenticate` 是服务端返回的认证要求。这里的响应头不会自动给客户端登录或签发 token。

## 动手：缺少认证头时，路由不再执行（L2）

新增目标：在已会读取请求头的依赖中加入一个拒绝分支，区分正常返回与抛出异常的后果。

保留上一题作答，在 `practice/10_header_required.py` 中编写独立应用：

1. 编写 `get_required_authorization()`，沿用 `authorization: Annotated[str | None, Header()] = None` 读取头。
2. 缺少头时抛出 401 的 `HTTPException`，提供字符串 `detail` 和 `WWW-Authenticate: Bearer` 响应头；有头时正常返回收到的原始字符串。函数返回类型标为 `str`：缺头分支抛出异常，不正常返回 `None`。
3. 声明 `GET /demo/header-required`，通过 `Depends(get_required_authorization)` 接收字符串，返回 `{"received": true}`，其中 Python 布尔值应写 `True`。这个字段只表示原始头已收到。
4. 在依赖开头与路由开头各打印一句不同的说明，方便观察缺头时路由是否执行；不打印或返回头值。

在 Memory v1 目录启动练习应用。

```sh
uv run --frozen --no-sync python -m uvicorn 10_header_required:app --app-dir practice --host 127.0.0.1 --port 8001
```

对照携带 `Authorization` 和缺少该头的请求。

```sh
curl -i -H 'Authorization: Bearer demo-token' http://127.0.0.1:8001/demo/header-required
curl -i http://127.0.0.1:8001/demo/header-required
```

| 请求 | 状态与正文 | 需要观察的执行过程 |
|---|---|---|
| 携带示例头 | 200，`{"received":true}` | 依赖正常返回，路由执行 |
| 缺少头 | 401，`{"detail":"你设置的错误说明"}`；有 `WWW-Authenticate: Bearer` 响应头 | 进入依赖后抛出异常，路由不执行 |

本题只判断请求头是否存在。[下一篇](11-手写Bearer凭证提取.md)再拆分认证方式与凭证。

完成后通知 AI 检查，并说明：缺少头时为什么不进入路由；与上一题返回 `None` 有什么区别。还可结合代码说明，`str | None` 与 `= None` 分别负责什么。

## 资料

- [FastAPI：抛出 `HTTPException` 与错误响应](https://fastapi.tiangolo.com/tutorial/handling-errors/#use-httpexception)
- [FastAPI：为错误响应添加头](https://fastapi.tiangolo.com/tutorial/handling-errors/#add-custom-headers)
- [FastAPI：请求头参数](https://fastapi.tiangolo.com/tutorial/header-params/)
