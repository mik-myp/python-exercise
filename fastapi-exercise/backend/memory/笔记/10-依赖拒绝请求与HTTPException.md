# Memory 10：依赖拒绝请求与 HTTPException

最近更新：2026-11-23

上一篇中缺少请求头时，依赖返回 `None`，路由仍然会继续执行并返回 `200`。但对于受保护接口，缺少凭证必须按 [共同接口契约](../../API.md#2-认证与隔离) 直接返回 `401`，绝不能进入业务逻辑。本篇讲清依赖如何用 `HTTPException` 中断请求。

---

## 1. 为什么 `return None` 拦不住路由

在 FastAPI 中，`return None` 依然是一次**正常返回**——框架会如实把 `None` 交给路由参数并继续执行路由。

要在进入路由前短路拒绝，依赖必须用 `raise` 抛出异常。异常中断正常执行流后，交由 FastAPI 的异常处理器转换成 HTTP 错误响应。

---

## 2. `HTTPException` 拦截流程与示例

`HTTPException` 携带 `status_code`、`detail` 和可选的 `headers`。应用只需在判定失败处抛出它，无需自己构造 `Response`：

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

对比两次请求的执行轨迹：

| 请求 | 打印到的日志 | HTTP 响应 | 路由是否执行 |
|---|---|---|---|
| 带 `X-Study-Word: FastAPI` | `1 -> 2 -> 3` | `200 {"message":"你好，FastAPI"}` | 执行 |
| 缺该请求头 | 只有 `1` | `400 {"detail":"缺少 X-Study-Word 请求头"}` | **不执行** |

**两个设计细节**：

- **为什么还要写 `= None` 而不是把 `Header()` 设为必填？** 如果声明为必填，缺头会被框架参数校验直接拦截并返回 `422`，压根进不到依赖里的判断逻辑。写 `= None` 才能让依赖接管缺失场景，按契约返回 `400` 或 `401` 与自定义响应头。
- **单次请求中断不影响服务**：`HTTPException` 只结束当前请求并返回错误响应，服务进程继续正常处理后续请求；返回类型 `-> str` 也只描述正常返回路径。

---

## 3. 辨析：`raise` 与 `return` 的根本差别

决定是否短路的是控制流语句（`raise` vs `return`），不是对象长什么样：

| 依赖中的写法 | FastAPI 如何对待 |
|---|---|
| `return {"detail": "缺少请求头"}` | 视为正常返回值，把字典传给路由继续执行 |
| `return HTTPException(...)` | 视为正常返回值，把异常对象本身传给路由（不会抛出） |
| `raise HTTPException(...)` | **中断请求**，跳过路由，由框架生成错误响应 |

前两种都会按正常依赖返回值传给路由，即便路由标注了 `str` 也不会自动把它变成错误响应（见 [第 8 篇](08-依赖返回值与路由参数.md)）。

---

## 4. Memory 的 401 响应构造

认证失败时，除了状态码 `401` 和错误说明 `detail`，还必须通过 `headers` 附带 `WWW-Authenticate: Bearer`：

```python
raise HTTPException(
    status_code=401,
    detail="需要认证",
    headers={"WWW-Authenticate": "Bearer"},
)
```

客户端将收到状态码 `401`、响应体 `{"detail":"需要认证"}` 以及响应头 `WWW-Authenticate: Bearer`。记住两者方向相反：`Authorization` 是客户端发来的请求头，`WWW-Authenticate` 是服务端发回的认证挑战头。

下一步从完整 `Authorization` 头中拆出纯令牌字符串：[第 11 篇](11-手写Bearer凭证提取.md)。

---

## 对应脚本与资料

- 练习脚本：[10_header_required.py](../practice/10_header_required.py)
  ```bash
  # 在 fastapi-exercise/backend/memory/ 目录运行
  uv run uvicorn 10_header_required:app --app-dir practice --host 127.0.0.1 --port 8001
  curl -i -H 'Authorization: Bearer demo-token' http://127.0.0.1:8001/demo/header-required
  curl -i http://127.0.0.1:8001/demo/header-required
  ```
- 参考：[FastAPI：Use `HTTPException`](https://fastapi.tiangolo.com/tutorial/handling-errors/#use-httpexception) · [FastAPI：Add Custom Headers](https://fastapi.tiangolo.com/tutorial/handling-errors/#add-custom-headers) · [FastAPI：Header Parameters](https://fastapi.tiangolo.com/tutorial/header-params/)
