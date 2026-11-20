# Memory 内存版 11：手写 Bearer 凭证提取

最近更新：2026-11-20

承接 [Bearer 请求头](07-Bearer请求头.md)、[依赖读取请求头](09-依赖读取请求头.md)和[依赖拒绝请求](10-依赖拒绝请求与HTTPException.md)。此前依赖取得整个 `Authorization` 头值，有头就正常返回；现在需要判断认证方式，并把令牌字符串从头值里取出，供后续 JWT 验证使用。

本次新增的是凭证提取的判断。仍用普通字符串操作实现，完成后再对照 FastAPI 的 `HTTPBearer`。依赖、路由、401 和认证响应头沿用前面已讲内容；本篇只取得令牌，不检查签名、过期或用户存在性。

## 从整个头值到令牌字符串

对于 `Authorization: Bearer Demo-Token`，`Header()` 取得整个值 `"Bearer Demo-Token"`，不会自动拆分。依赖要把它分成认证方式 `Bearer` 和凭证 `Demo-Token`；后者才是后续交给 `jwt.decode()` 的字符串。

沿用[第 07 篇的拆分](07-Bearer请求头.md#先用普通-python-看清拆分)，这次把“拆开”“处理分隔空格”“比较方式”分开；每个字符串操作只负责其中一步：

| 操作 | 得到什么 | 边界 |
|---|---|---|
| `partition(" ")` | 认证方式、首个空格、剩余部分 | 没有空格也返回三段，不自动报格式错误 |
| `remainder.lstrip(" ")` | 去掉剩余部分左侧的普通空格 | 不处理内部字符或制表符 |
| `scheme.lower()` | 用于比较的小写认证方式 | 不应用到凭证内容 |

因此多个普通空格仍可作为分隔部分，但不能把整个头值统一小写，也不能靠 `partition()` 没报错就认定凭证存在。下面先观察正常格式，再由后面的分支判断拒绝条件。

下面是独立的 Python 3.13 示例，只观察字符串拆分；其中 `Demo-Token` 是示例文字，不是有效 JWT。可在 Memory v1 目录运行 `uv run --frozen --no-sync python`，进入交互终端后执行：

```python
authorization = "bEaReR   Demo-Token"
scheme, separator, remainder = authorization.partition(" ")
token = remainder.lstrip(" ")

print(repr(scheme))
print(repr(separator))
print(repr(remainder))
print(repr(token))
print(scheme.lower() == "bearer")
```

依次输出：

```text
'bEaReR'
' '
'  Demo-Token'
'Demo-Token'
True
```

第一个空格由 `partition()` 分开，剩余两个前导空格由 `lstrip(" ")` 清除。判断使用小写后的认证方式，返回值保留原凭证 `"Demo-Token"`。解析的结果是一个可供下一步使用的字符串，不意味着它已经通过 JWT 验证。

比较时还要注意调用括号：`scheme.lower` 是方法对象，`scheme.lower()` 才是小写字符串。写成 `scheme.lower != "bearer"` 比较的是方法与字符串，会把正常输入也拒绝；这里要比较的是调用结果。

## 什么情况下提取，什么情况下拒绝？

沿用[共同认证契约](../../API.md#2-认证与隔离)，不能取得 Bearer 凭证时，返回 401 和 `WWW-Authenticate: Bearer`。依赖需要先处理缺少头的情况，确认拿到字符串后才调用字符串方法；`None` 没有 `partition()` 方法。

取得原始头后，按顺序检查它是否存在、是否含分隔符、认证方式是否为 Bearer，以及凭证是否非空。检查顺序确保缺少头时不会对 `None` 调用字符串方法；各输入对应的结果如下：

| 输入情况 | 原因与处理 |
|---|---|
| `Bearer Demo-Token` | 方式正确、凭证非空，正常返回 `"Demo-Token"` |
| `bearer Demo-Token` 或 `bEaReR Demo-Token` | 认证方式不区分大小写，同样返回 `"Demo-Token"` |
| `Bearer   Demo-Token` | 多个普通空格是分隔部分，返回同一凭证 |
| 没有 `Authorization`，或头值为空 | 没有可提取的凭证，抛出 401 |
| `Basic Demo-Token` | 不是本接口要求的 Bearer 方式，抛出 401 |
| `Bearer`、`Bearer ` 或后面只有空格 | 没有令牌字符串，抛出 401 |

错误分支使用上一切片的 `raise HTTPException(...)`；正常分支返回一个字符串，依赖的返回类型和路由接收类型都写 `str`。

看依赖的 `return` 就能知道路由会收到什么：`return authorization` 传递整个头值，`return token` 传递拆出的凭证。[`Depends` 传递的是实际返回值](08-依赖返回值与路由参数.md#用-depends-声明参数由谁提供)。本篇成功只说明格式检查通过；`token` 仍可能不是 JWT，签名、过期和用户存在性要留给后续步骤。

这里没有实现完整的 HTTP 凭证语法，也没有限制 `Demo-Token` 的字符集合。提取只负责分离认证方式和凭证；提取后的字符串仍要经过[后续认证步骤](07-Bearer请求头.md#取出令牌后为什么还不能认定登录有效)。

## 动手：在依赖中取出 Bearer 凭证（L2）

新增目标：在已会的头输入和拒绝流程中，加入 Bearer 凭证提取的判断。

保留前面的作答，自己编写 `practice/11_bearer_token.py`：

1. 创建独立 FastAPI 应用。编写 `get_bearer_token()`，沿用 `authorization: Annotated[str | None, Header()] = None` 读取头；用上面的字符串操作提取凭证。
2. 按上表处理正常与拒绝情况。拒绝时抛出 401，使用相同的字符串错误说明，并带上 `WWW-Authenticate: Bearer`。正常时只返回令牌部分，返回类型标为 `str`。
3. 声明 `GET /demo/token-info`，路由参数通过 `Depends(get_bearer_token)` 接收字符串，返回 `{"token_length": len(token)}`。`len(token)` 取得字符串的字符数，用来观察路由收到的是否只是令牌；不返回或打印令牌内容。
4. 在依赖开头和路由开头各打印一句说明，观察拒绝请求时路由是否执行。

在 Memory v1 目录[启动练习应用](../README.md#运行演示应用)。

```sh
uv run --frozen --no-sync python -m uvicorn 11_bearer_token:app --app-dir practice --host 127.0.0.1 --port 8001
```

先观察正常请求。

```sh
curl -i -H 'Authorization: Bearer Demo-Token' http://127.0.0.1:8001/demo/token-info
```

预期 200，`{"token_length":10}`。把认证方式改为 `bEaReR`、把分隔部分改为三个普通空格，也应得到同样结果。

再观察三类拒绝请求：

```sh
curl -i http://127.0.0.1:8001/demo/token-info
curl -i -H 'Authorization: Basic Demo-Token' http://127.0.0.1:8001/demo/token-info
curl -i -H 'Authorization: Bearer' http://127.0.0.1:8001/demo/token-info
```

三次都应返回 401、同一错误说明及认证响应头。只有依赖打印说明，路由不执行。

完成后通知 AI 检查，并解释：为什么只对 `scheme` 转小写？路由收到的是整个头值，还是凭证部分？

## 资料

- [RFC 6750 §2.1：Bearer 请求头与分隔空格](https://www.rfc-editor.org/rfc/rfc6750.html#section-2.1)
- [RFC 9110 §11.1：认证方式名称不区分大小写](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.1)
- [Python 3.13：`str.partition()`](https://docs.python.org/3.13/library/stdtypes.html#str.partition)、[`str.lower()`](https://docs.python.org/3.13/library/stdtypes.html#str.lower)与 [`str.lstrip()`](https://docs.python.org/3.13/library/stdtypes.html#str.lstrip)
