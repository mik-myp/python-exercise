# Memory 内存版 12：HTTPBearer 与凭证对象

最近更新：2026-11-20

承接[手写 Bearer 凭证提取](11-手写Bearer凭证提取.md)：读取 `Authorization`，拆分认证方式与凭证，判断是否能继续；正常时交出结果，失败时抛出 401。本篇把手写依赖换成 FastAPI 的 `HTTPBearer`，对照参数怎样接、成功时拿到什么，以及哪些验证仍需应用完成。

必要前置是 `Depends` 的调用与传值、对象属性访问，以及依赖抛出异常后路由不执行。本篇沿用项目锁定的 Python 3.13 和 FastAPI 0.143.0；JWT 验证与用户查找仍由后续认证依赖负责。

## 为什么使用 HTTPBearer？

`HTTPBearer` 是 FastAPI 提供的 Bearer 凭证提取工具。它读取 `Authorization`，判断认证方式，并按配置处理缺失或格式不匹配的凭证。使用它后，应用不必在每个入口重复拆分请求头；JWT 签名和当前用户仍由应用负责。

它还会在 OpenAPI（用于描述 HTTP API 的规范）接口说明中登记 Bearer 安全方案，让 `/docs` 知道请求应携带 Bearer 令牌。与[官网 OAuth2 示例的对照](#与官网的-oauth2passwordbearer-有什么关系)放在练习之后，按需阅读。

## 先创建工具，再让 Depends 调用它

从 `fastapi.security` 导入两个名称：

| 名称 | 用途 |
|---|---|
| `HTTPBearer` | 创建负责读取和提取凭证的依赖对象 |
| `HTTPAuthorizationCredentials` | 表示成功提取后的结果对象，包含 `scheme` 和 `credentials` 两个字符串属性 |

创建依赖对象的写法是：

```python
security = HTTPBearer()
```

这行在应用加载时创建工具，并没有处理请求。路由再把这个对象交给依赖系统：

```python
auth: Annotated[HTTPAuthorizationCredentials, Depends(security)]
```

两处看起来都与调用有关，但发生在不同时机：

| 时机 | 代码或框架动作 | 产生什么 |
|---|---|---|
| 应用加载 | `HTTPBearer()` 创建 `security` | 可调用的依赖工具对象 |
| 声明路由 | `Depends(security)` 登记提供者 | 依赖关系，尚未处理请求 |
| 处理请求 | FastAPI 调用 `security` | 凭证对象，或抛出认证异常 |

普通函数与可调用对象都可作为依赖。这里不写 `Depends(security())`，因为需要交给框架的是提供者本身；请求到来后才由框架调用它，不需要在参数声明中手动传请求。

## 结果对象与令牌字符串怎样区分？

请求头为 `Authorization: Bearer Demo-Token` 时，路由收到的 `auth` 是一个 `HTTPAuthorizationCredentials` 对象：

| 表达式 | 值与类型 |
|---|---|
| `auth` | 凭证对象，不是字符串 |
| `auth.scheme` | 字符串 `"Bearer"` |
| `auth.credentials` | 字符串 `"Demo-Token"` |

`auth` 是路由参数名，可以换名；`.scheme` 与 `.credentials` 是结果对象的固定属性。后续传给 `jwt.decode()` 的是 `auth.credentials`，不是整个 `auth` 对象，也不是认证方式字符串。

上一切片手写的 `get_bearer_token()` 只返回字符串；`HTTPBearer` 返回带两个属性的对象。这里遵循[依赖结果按实际返回值传递](08-依赖返回值与路由参数.md#参数类型会自动转换依赖的返回值吗)的规则。选择 `HTTPBearer` 后，路由或下一个依赖必须按对象形状读取 `auth.scheme` 和 `auth.credentials`，不能继续把返回值当作纯字符串。

判断认证方式时仍然不区分大小写，但返回的 `scheme` 保留收到的写法。例如 `bEaReR Demo-Token` 可以成功提取，结果中的 `scheme` 为 `"bEaReR"`，`credentials` 为 `"Demo-Token"`。

## 最小完整示例：观察凭证对象

这个独立的演示应用返回认证方式，以及凭证是否恰好等于示例文字 `Demo-Token`。借此观察多余空格有没有留在凭证中。可保存为 Memory v1 目录中的 `practice/http_bearer_demo.py`。

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

app = FastAPI()
security = HTTPBearer()


@app.get("/demo/auth-scheme")
def read_auth_scheme(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(security)],
):
    print("执行路由", flush=True)
    return {
        "scheme": auth.scheme,
        "matches_demo_token": auth.credentials == "Demo-Token",
    }
```

在 Memory v1 目录启动。操作步骤见[运行演示应用](../README.md#运行演示应用)。

```sh
uv run --frozen --no-sync python -m uvicorn http_bearer_demo:app --app-dir practice --host 127.0.0.1 --port 8001
```

六次请求保持路由不变，只改变认证头。先对照提取成功时的大小写与分隔空格，再观察缺失或错误格式：

```sh
curl -i -H 'Authorization: Bearer Demo-Token' http://127.0.0.1:8001/demo/auth-scheme
curl -i -H 'Authorization: bEaReR Demo-Token' http://127.0.0.1:8001/demo/auth-scheme
curl -i -H 'Authorization: bEaReR   Demo-Token' http://127.0.0.1:8001/demo/auth-scheme
curl -i http://127.0.0.1:8001/demo/auth-scheme
curl -i -H 'Authorization: Basic Demo-Token' http://127.0.0.1:8001/demo/auth-scheme
curl -i -H 'Authorization: Bearer' http://127.0.0.1:8001/demo/auth-scheme
```

按本项目 FastAPI 0.143.0 的默认配置，预期结果逐项对应如下：

| 本次认证头 | 状态 | 路由中的值与执行情况 |
|---|---|---|
| `Bearer Demo-Token` | 200 | `scheme="Bearer"`，匹配示例凭证 |
| `bEaReR Demo-Token` | 200 | `scheme="bEaReR"`，匹配示例凭证 |
| `bEaReR   Demo-Token` | 200 | `scheme="bEaReR"`，匹配示例凭证 |
| 没有头 | 401 | 路由不执行 |
| `Basic Demo-Token` | 401 | 路由不执行 |
| `Bearer` | 401 | 路由不执行 |

第二、三行只改变分隔空格数量，`matches_demo_token` 仍为 `true`，说明传入路由的字符串恰好等于 `"Demo-Token"`。认证方式比较不区分大小写，但 `.scheme` 不会统一改为 `"Bearer"`；接收字符串与判断方式是两个动作。

后三行使用同一默认拒绝响应：正文为 `{"detail":"Not authenticated"}`，带有 `WWW-Authenticate: Bearer`。它们在依赖中停止，所以没有路由打印。

## 默认错误处理与提取边界

先看无凭证时要由谁决定继续还是拒绝：

| 配置 | 缺少头、方式不对或凭证为空时 | 后续代码责任 |
|---|---|---|
| 默认 `auto_error=True` | 抛出认证异常 | FastAPI 0.143.0 中按上述 401、正文和认证头响应 |
| `auto_error=False` | 正常返回 `None` | 调用方接收可空结果并决定处理方式 |

第二种配置不是关闭 JWT 验证，因为工具本来就不验证 JWT；它只是把提取失败的决定权交给下游。本篇保持默认 True。行为按项目锁定版本理解，不用旧教程的默认 403 推断当前响应。

上表的空格结果来自本锁定版本的实现：按第一个普通空格拆分，再对凭证部分调用 `strip()`。拆分剩余值若为 `"  Demo-Token  "`，清理后就是 `"Demo-Token"`；只有空白时则变为空字符串并被拒绝。第 11 篇手写代码使用 `lstrip(" ")`，会保留末尾空格，二者不能因为正常输入相同就视为所有边界都相同。

这里核对的是当前版本的提取行为，不把它推广为任意令牌的规范化规则；后续仍将提取出的字符串交给令牌验证层。

示例中的 `Demo-Token` 能进入路由，因为 `HTTPBearer` 只要求提取到非空 Bearer 凭证。它不是有效 JWT；本例故意用它证明提取层不会代替[JWT 验证和用户查找](07-Bearer请求头.md#取出令牌后为什么还不能认定登录有效)。能进入路由只说明凭证格式层通过，不能据此得出当前用户身份。

## 动手：使用凭证对象（L1）

新增目标：用 `HTTPBearer` 提供的对象读取认证方式与凭证，替代手写字符串依赖的接法。保留此前作答，自己编写 `practice/12_bearer_credentials.py`：

1. 创建独立应用和 `HTTPBearer()` 对象，保持默认配置。
2. 声明 `GET /demo/token-info`，通过 `Depends` 接收 `HTTPAuthorizationCredentials` 对象。返回 `scheme` 与 `token_length` 两个字段，分别来自认证方式属性与凭证字符串的长度。
3. 路由开始时打印一句说明，用于观察失败请求是否进入路由。

启动命令沿用上例，把应用入口换成 `12_bearer_credentials:app`。手动请求时把路径换成 `/demo/token-info`：

- `Bearer Demo-Token` 应返回 200、`{"scheme":"Bearer","token_length":10}`。
- `bEaReR   Demo-Token` 应返回 200、`{"scheme":"bEaReR","token_length":10}`。
- 缺少头、`Basic Demo-Token`、`Bearer` 后没有凭证或只有空格，应返回默认的 401、错误正文及认证响应头，路由不执行。

不需要在这一题添加手写拆分、JWT 验证或用户查找。完成后通知 AI 检查，并说明：路由拿到的是什么类型，哪个属性是后续 JWT 验证需要的字符串。

## 与官网的 OAuth2PasswordBearer 有什么关系？

**选读。** [官网安全教程](https://fastapi.tiangolo.com/tutorial/security/)用 OAuth2 的密码流程演示如何先取令牌、再访问受保护接口。OAuth2 是授权框架，有多种流程；[Bearer 和 JWT](07-Bearer请求头.md#bearer-与-jwt-分别描述什么)分别描述凭证如何使用和令牌采用的格式。使用 Bearer 或 JWT 并不意味着实现了 OAuth2。

| 对照位置 | 官网密码流程示例 | Memory 当前方案 |
|---|---|---|
| 令牌接口的输入 | `OAuth2PasswordRequestForm` 读取表单 | 按[共同契约](../../API.md#2-认证与隔离)读取 JSON |
| OpenAPI 声明 | OAuth2 密码流程和令牌接口地址 | HTTP Bearer 安全方案 |
| `/docs` 的授权操作 | 输入用户名和密码，由文档界面向声明的地址提交表单 | 先调用 JSON 登录，再把令牌填进授权框 |
| 后续请求的凭证提取 | `OAuth2PasswordBearer` 从 `Authorization: Bearer <token>` 返回字符串 | 同一个请求头格式，`HTTPBearer` 返回凭证对象 |

`tokenUrl` 在 OpenAPI 中声明获取令牌的地址；它不创建路由，也不会让依赖在收到受保护请求时访问该地址。两种工具都只提取凭证，验证 JWT 和查找用户仍由应用处理。Memory 使用 `HTTPBearer`，使 `/docs` 的交互与 JSON 登录一致；只换成 `OAuth2PasswordBearer` 会让 `/docs` 提交的表单与 JSON 接口不匹配。

[RFC 9700 §2.4](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.4)明确禁止使用 OAuth2 密码授权类型，针对的是这一种流程。换成 JSON 也不会自动消除直接传递密码的风险。需要接入第三方或统一登录时，再学习[授权码流程与 PKCE](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.1.1)（用于防止授权码被冒用）；需要标准化的身份信息时，再了解 OpenID Connect。

可等 Memory 登录和当前用户接口完成后再做小对照：只观察 `OAuth2PasswordBearer` 的返回值、`tokenUrl` 和 `/docs` 的表单提交，无须重做整套认证。这不是继续实现 Memory 的前置条件。

## 资料

- [FastAPI：HTTPBearer](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer)与[HTTPAuthorizationCredentials](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPAuthorizationCredentials)
- [FastAPI：OAuth2PasswordBearer 与 tokenUrl](https://fastapi.tiangolo.com/tutorial/security/first-steps/)、[密码流程的表单输入](https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/)与[JWT 验证和当前用户](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [FastAPI：把可调用对象作为依赖](https://fastapi.tiangolo.com/advanced/advanced-dependencies/#a-callable-instance)
- [FastAPI 0.143.0：安全工具源码](https://github.com/fastapi/fastapi/blob/0.143.0/fastapi/security/http.py)与[请求头拆分源码](https://github.com/fastapi/fastapi/blob/0.143.0/fastapi/security/utils.py)
