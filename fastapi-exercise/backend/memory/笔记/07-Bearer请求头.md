# Memory 07：Bearer 请求头

最近更新：2026-11-23

前几篇直接把 JWT 字符串交给 `jwt.decode()`。进入 FastAPI 后，第一步要解决“客户端怎么把令牌传给服务端”。本篇厘清 `Authorization: Bearer` 请求头格式、Bearer 与 JWT 的分工，以及后续完整的四段认证链路。

---

## 1. 受保护请求如何携带令牌

按 [共同接口契约](../../API.md#2-认证与隔离)，登录接口在响应 JSON 的 `access_token` 中返回令牌。客户端调用后续受保护接口时，必须主动把它放进 `Authorization` 请求头——HTTP 无状态，服务端不会自动记住上一次登录：

```http
GET /api/v1/users/me HTTP/1.1
Host: 127.0.0.1:8001
Authorization: Bearer demo-token
```

| 组成部分 | 示例值 | 含义 |
|---|---|---|
| 请求头名 | `Authorization` | 携带认证凭证的 HTTP 请求头（与 URL、请求体独立） |
| 认证方案（Scheme） | `Bearer` | 告知服务端按 Bearer 持票方式解析凭证 |
| 凭证（Token） | `demo-token` | 交给后续验签步骤的纯令牌字符串 |

**格式边界**：

- `Bearer` 与令牌之间以空格分隔；解析层必须把前缀去掉，传给 `jwt.decode()` 的只有纯令牌字符串。
- 认证方案名 `Bearer` **不区分大小写**（RFC 9110 §11.1），但后面的令牌内容参与签名计算，**大小写和字符都不可改动**。

---

## 2. Bearer 与 JWT 分别解决什么问题

| 概念 | 解决的问题 | 在 Memory 中的角色 |
|---|---|---|
| Bearer | 客户端如何提交凭证 | 把令牌放进 `Authorization: Bearer <token>` |
| 签名 JWT | 凭证如何承载声明并防篡改 | 提取后的字符串交由 PyJWT 验签与校验 `sub`/`exp` |

Bearer 协议本身并不要求令牌一定是 JWT，看到 `Bearer` 前缀也不代表后面的令牌有效。客户端只需持有并提交令牌，无需重复发送密码，也绝不能持有服务端签名密钥。

> **传输安全前提**：JWT 签名能防篡改，但不能防窃听（Payload 是明文 Base64URL）。生产环境必须通过 **HTTPS（TLS）** 传输登录密码与 Bearer 令牌；本机 `http://127.0.0.1` 仅用于本地开发演示。

---

## 3. 用普通 Python 观察拆分

在接入框架之前，用 `str.partition(" ")` 可以直观看清请求头值如何拆成“方案 + 分隔空格 + 令牌”：

```python
authorization = "Bearer demo-token"
scheme, separator, token = authorization.partition(" ")

print(scheme)           # Bearer
print(repr(separator))  # ' '
print(token)            # demo-token
```

这段代码只演示标准格式的拆解，未处理缺头、方案不对、多空格或空令牌，也不做任何 JWT 校验。完整的边界判断见 [第 11 篇](11-手写Bearer凭证提取.md)。

---

## 4. 提取成功 ≠ 认证成功：四段完整链路

客户端可以在 `Bearer ` 后面填入任意字符串（例如 `Bearer not-a-jwt`）。**提取凭证只回答“收到了什么字符串”，后续校验才回答“是否认可这个身份”**。

Memory 每次受保护请求必须依次走完四步：

```text
Authorization 请求头
  -> 1. 确认 Bearer 方案并提取纯令牌字符串
  -> 2. jwt.decode() 验签、校验必填 sub/exp 与有效期
  -> 3. 用可信 sub 查询当前用户存储
  -> 4. 将当前用户交给业务路由
```

前 3 步任一环节失败，均按契约返回 `401 Unauthorized`，并附带响应头 `WWW-Authenticate: Bearer`。

> **别混淆两个头的方向**：`Authorization` 是客户端发给服务端的**请求头**（提交凭证）；`WWW-Authenticate: Bearer` 是服务端拒绝时返回的**响应头**（告知客户端需要 Bearer 认证）。

下一步从 [第 8 篇](08-依赖返回值与路由参数.md) 开始，用 FastAPI 的依赖系统把这条链路逐步组装起来。

---

## 对应脚本与资料

- 概念篇（无独立练习脚本）
- 参考：[RFC 6750 §2.1：Bearer 请求头格式](https://www.rfc-editor.org/rfc/rfc6750.html#section-2.1) · [RFC 6750 §5.3：TLS 保护令牌](https://www.rfc-editor.org/rfc/rfc6750.html#section-5.3) · [OWASP：传输安全](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#transmit-passwords-only-over-tls-or-other-strong-transport) · [RFC 9110 §11.1：认证方案大小写](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.1) · [Python 3.13：`str.partition()`](https://docs.python.org/3.13/library/stdtypes.html#str.partition) · [FastAPI：`HTTPBearer`](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer)
