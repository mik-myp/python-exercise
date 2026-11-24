# Memory 12：HTTPBearer 与凭证对象

最近更新：2026-11-23

上一篇手写了 `Authorization: Bearer` 请求头拆解。FastAPI 内置了 `HTTPBearer` 工具，可以直接完成同类提取，并在 OpenAPI（`/docs`）中自动登记 Bearer 安全方案。本篇讲清 `HTTPBearer` 的调用时机、凭证对象形状、版本边界，以及它与官网 `OAuth2PasswordBearer` 的核心区别。

---

## 1. 创建工具与交给 `Depends` 的时机

从 `fastapi.security` 导入两个核心类型：

| 名称 | 作用 |
|---|---|
| `HTTPBearer` | 创建负责读取 `Authorization` 并提取 Bearer 凭证的可调用依赖对象 |
| `HTTPAuthorizationCredentials` | 提取成功后的结果对象，包含 `scheme` 和 `credentials` 两个字符串属性 |

```python
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

security = HTTPBearer()  # 应用加载时创建工具对象

# 路由或依赖参数中登记提供者（不写 security()）
# auth: Annotated[HTTPAuthorizationCredentials, Depends(security)]
```

三个发生时机不要混淆：

| 时机 | 动作 | 产出 |
|---|---|---|
| 应用加载 | `HTTPBearer()` | 可调用的依赖对象 `security` |
| 路由声明 | `Depends(security)` | 登记依赖关系（尚未处理任何请求） |
| 收到请求 | FastAPI 调用 `security` | 返回凭证对象，或抛出 `401` 中断请求 |

普通函数和实现了 `__call__` 的可调用对象都可以作为依赖；这里同样传对象本身 `Depends(security)`，而不是 `Depends(security())`。

---

## 2. 凭证对象与纯字符串的区别

请求头为 `Authorization: Bearer Demo-Token` 时，`HTTPBearer` 返回的是 `HTTPAuthorizationCredentials` 实例，而不是纯字符串：

| 表达式 | 值与类型 | 用途 |
|---|---|---|
| `auth` | `HTTPAuthorizationCredentials` 对象 | 参数接收容器（参数名可自定义） |
| `auth.scheme` | `str`，如 `"Bearer"` 或 `"bEaReR"` | 收到的原始认证方案名（匹配不区分大小写，但**原样保留大小写**） |
| `auth.credentials` | `str`，如 `"Demo-Token"` | 纯令牌字符串，**后续传给 `jwt.decode()` 的是它** |

相比第 11 篇手写函数直接返回字符串，`HTTPBearer` 返回的是对象。按 [第 8 篇](08-依赖返回值与路由参数.md) 的规则，下游必须按实际返回对象读取 `auth.credentials`，不能把 `auth` 当成字符串。

---

## 3. 最小示例与六组请求对照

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

在项目锁定的 **FastAPI 0.143.0** 默认配置下，六种请求头的实测结果如下：

| `Authorization` 请求头 | 状态码 | 响应与执行情况 |
|---|---|---|
| `Bearer Demo-Token` | `200` | `scheme="Bearer"`，`matches_demo_token=true` |
| `bEaReR Demo-Token` | `200` | `scheme="bEaReR"`，`matches_demo_token=true` |
| `bEaReR   Demo-Token` | `200` | `scheme="bEaReR"`，`matches_demo_token=true` |
| 缺少头 | `401` | `{"detail":"Not authenticated"}` + `WWW-Authenticate: Bearer`，路由不执行 |
| `Basic Demo-Token` | `401` | 同上，路由不执行 |
| `Bearer` | `401` | 同上，路由不执行 |

> **关键边界**：示例里的 `"Demo-Token"` 能正常进入路由，正好说明 `HTTPBearer` **只管提取格式合法的非空 Bearer 字符串，完全不验证 JWT，也不查用户**。

---

## 4. `auto_error` 与空白处理的版本边界

### `auto_error=True`（默认） vs `auto_error=False`

| 配置 | 提取失败时 | 下游职责 |
|---|---|---|
| `HTTPBearer()`（默认 `auto_error=True`） | 直接抛 `HTTPException` | FastAPI 0.143.0 返回 `401` 与 `WWW-Authenticate: Bearer` |
| `HTTPBearer(auto_error=False)` | 正常返回 `None` | 下游需接收 `... \| None` 并自行决定拒绝或放行 |

- **别拿旧教程套新版本**：部分旧教程里 `HTTPBearer` 默认返回 `403`，但本项目锁定的 FastAPI 0.143.0 已按标准返回 `401`。
- `auto_error=False` 只是把“提取失败怎么处理”交回下游，不是“关闭 JWT 验证”。

### 与第 11 篇手写提取的细微差异

FastAPI 0.143.0 的 `HTTPBearer` 按首个普通空格拆分后，会对凭证部分执行 `strip()`：`"  Demo-Token  "` 会被裁成 `"Demo-Token"`，全空白则视为空字符串并拒绝。第 11 篇手写的 `lstrip(" ")` 只去前导空格、保留末尾空格——两者在正常输入上结果一致，但在首尾空白边界上并不等价。

---

## 5. `HTTPBearer` vs 官网 `OAuth2PasswordBearer` 与 RFC 9700

FastAPI 官方安全教程常使用 `OAuth2PasswordBearer` 演示认证。但 **使用 Bearer 或 JWT 不等于实现了 OAuth2**，二者解决的场景不同：

| 维度 | 官网 OAuth2 密码流程示例 | Memory 当前方案 |
|---|---|---|
| 登录接口输入 | `OAuth2PasswordRequestForm`（表单） | JSON 请求体（见 [共同接口契约](../../API.md#2-认证与隔离)） |
| OpenAPI 安全方案 | OAuth2 Password Flow（声明 `tokenUrl`） | HTTP Bearer |
| `/docs` 授权框交互 | 输入账号密码，由文档页向 `tokenUrl` 发**表单**请求 | 先调 JSON 登录，再把令牌粘进授权框 |
| 后续请求提取结果 | `OAuth2PasswordBearer` 返回纯 `str` | `HTTPBearer` 返回 `HTTPAuthorizationCredentials` 对象 |

**三个容易误解的点**：

1. **`tokenUrl` 只是 OpenAPI 文档说明**：它不会创建登录路由，也不会在收到受保护请求时去请求该地址。若在 Memory 里只换成 `OAuth2PasswordBearer`，`/docs` 授权框会发表单，与 JSON 登录接口不匹配。
2. **两者都不验证 JWT**：无论用哪一个，验签、过期检查和查用户都仍由应用代码负责。
3. **安全演进（RFC 9700）**：[RFC 9700 §2.4](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.4) 已明确禁止 OAuth2 密码授权类型（ROPC）；改成 JSON 提交密码只是避免误宣称 OAuth2，并不能自动消除客户端直接触碰密码的风险。需要接入第三方或统一登录时，应使用[授权码流程 + PKCE](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.1.1)；需要标准化身份信息时再引入 OpenID Connect。

下一步把凭证对象交给中间依赖，搭建多层依赖链：[第 13 篇](13-依赖也可以有依赖.md)。

---

## 对应脚本与资料

- 练习脚本：[12_bearer_credentials.py](../practice/12_bearer_credentials.py)
  ```bash
  # 在 fastapi-exercise/backend/memory/ 目录运行
  uv run uvicorn 12_bearer_credentials:app --app-dir practice --host 127.0.0.1 --port 8001
  curl -i -H 'Authorization: Bearer Demo-Token' http://127.0.0.1:8001/demo/token-info
  curl -i -H 'Authorization: bEaReR   Demo-Token' http://127.0.0.1:8001/demo/token-info
  curl -i http://127.0.0.1:8001/demo/token-info
  ```
- 参考：[FastAPI：`HTTPBearer`](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer) · [FastAPI：`HTTPAuthorizationCredentials`](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPAuthorizationCredentials) · [FastAPI：Callable Instance](https://fastapi.tiangolo.com/advanced/advanced-dependencies/#a-callable-instance) · [FastAPI：OAuth2 教程](https://fastapi.tiangolo.com/tutorial/security/first-steps/) · [FastAPI 0.143.0：`security/http.py`](https://github.com/fastapi/fastapi/blob/0.143.0/fastapi/security/http.py) · [`security/utils.py`](https://github.com/fastapi/fastapi/blob/0.143.0/fastapi/security/utils.py) · [RFC 9700 §2.4](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.4)
