# Memory 内存版 07：Bearer 请求头

最近更新：2026-11-18

承接 [JWT 主体与当前用户](05-JWT主体与当前用户.md)和[签名密钥配置](06-从环境变量读取签名密钥.md)。此前的练习直接把令牌交给 `jwt.decode()`；进入 FastAPI 后，先要解决令牌怎样从客户端来到服务端。

Memory 用认证保护当前用户接口和各自的书架数据。本篇只讲如何传递令牌；后续再用 FastAPI 的依赖接入其余步骤。

## 登录后，下一次请求怎样带上令牌？

根据[共同接口契约](../../API.md#2-认证与隔离)，登录成功后，响应 JSON 的 `access_token` 字段给出令牌字符串。客户端随后调用受保护的接口时，把这个字符串放进 `Authorization` 请求头。

**请求头**是 HTTP 请求中随请求一起发送的名称和值，用来传递附加信息。它和 URL、JSON 请求体是不同的位置。下面用 `demo-token` 占位，展示当前用户接口的请求格式；它不是有效 JWT，也不是实际运行结果。

```http
GET /api/v1/users/me HTTP/1.1
Host: 127.0.0.1:8001
Authorization: Bearer demo-token
```

| 部分 | 本例的值 | 含义 |
|---|---|---|
| 请求头名称 | `Authorization` | 放置认证凭证的头 |
| 认证方式 | `Bearer` | 告诉服务端按 Bearer 方式处理凭证 |
| 凭证 | `demo-token` | 要交给后续验证步骤的令牌字符串 |

`Bearer` 与令牌之间有空格。传给 `jwt.decode()` 的应当是令牌字符串，不包含前面的 `Bearer `。认证方式名称不区分大小写，但令牌本身不能随意改动大小写或内容。

客户端需要为每次受保护的请求携带令牌。服务端不会仅凭“这个客户端刚登录过”，就自动知道下一个请求对应哪个用户。

## Bearer 与 JWT 分别描述什么？

Bearer 表示凭证的使用方式：持有者提交这张令牌，服务端验证它后决定是否接受认证。客户端无须在每次请求中再提交密码，也不需要拿服务端的签名密钥来证明身份。

JWT 描述本项目采用的令牌格式，以及其中的内容和签名。Bearer 本身没有规定令牌必须是 JWT；Memory 选择把已学过的 JWT 用作 Bearer 凭证。因此，仅看到 `Bearer` 前缀不能判断后面的字符串是否有效。

JWT 签名能帮助服务端发现内容被改动，但不能防止传输中的令牌被读取。实际部署时用 HTTPS（通过 TLS 加密的 HTTP 连接）传输登录密码和 Bearer 令牌。笔记中的 `http://127.0.0.1` 仅用于本机演示，使用的是示例凭证。

## 先用普通 Python 看清拆分

先观察没有框架参与时，头值里要拆出的两部分。Python 的 `str.partition(" ")` 会按第一个空格把字符串拆成三个值：空格前的部分、空格本身、空格后的剩余部分。可以用三个变量分别接收。

下面是独立示例，只需要 Python 3.13；可直接在 Python 交互终端运行。这里用固定示例值观察格式。

```python
authorization = "Bearer demo-token"
scheme, separator, token = authorization.partition(" ")

print(scheme)
print(repr(separator))
print(token)
```

依次输出 `Bearer`、`' '` 和 `demo-token`。`repr()` 把空格显示在引号中，方便看见分隔符。此例只拆开一个已知格式的头值，没有处理缺少头、认证方式错误、空令牌等情况，也没有验证 JWT。它用于理解后续安全工具接收什么、返回什么，不是完整的认证实现。

## 取出令牌后，为什么还不能认定登录有效？

客户端能自行构造请求头，也能在 `Bearer` 后面写任意字符串。**取出令牌只解决“收到什么”，验证和用户查找才解决“是否接受这个身份”。**

接上此前的练习，Memory 需要按顺序完成：

```text
Authorization 头
    → 确认使用 Bearer 并取出令牌
    → jwt.decode() 验证签名、必填字段与过期时间
    → 用验证后的 sub 查找当前用户
    → 把找到的当前用户交给路由
```

令牌缺少、无效、过期，或者对应用户不存在时，按共同契约拒绝认证，返回 401，并附带响应头 `WWW-Authenticate: Bearer`。这是服务端返回给客户端的响应头；前面的 `Authorization` 是客户端发给服务端的请求头。

## 判断：一个能取出的字符串是否就能使用？（L2）

新增目标：区分“Bearer 凭证已取出”和“当前用户已通过认证”。本题只需在对话中解释，无须写脚本。

假设收到 `Authorization: Bearer not-a-jwt`，服务端已经成功取出 `not-a-jwt`。此时能否直接执行需要登录的路由？接下来还要完成哪些检查才能把当前用户交给路由？

## 资料

- [RFC 6750 §1.2、§2.1：Bearer 的含义与请求头格式](https://www.rfc-editor.org/rfc/rfc6750.html#section-2.1)
- [RFC 6750 §5.3：用 TLS 保护 Bearer 令牌](https://www.rfc-editor.org/rfc/rfc6750.html#section-5.3)与 [OWASP：保护密码传输](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#transmit-passwords-only-over-tls-or-other-strong-transport)
- [RFC 9110 §11.1：认证方式名称不区分大小写](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.1)
- [Python 3.13：`str.partition()`](https://docs.python.org/3.13/library/stdtypes.html#str.partition)
- [FastAPI：`HTTPBearer` 与凭证结果](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer)；项目锁定版本见 [uv.lock](../uv.lock)
