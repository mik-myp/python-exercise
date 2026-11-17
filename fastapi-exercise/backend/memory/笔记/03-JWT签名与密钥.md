# Memory 内存版 03：JWT 签名与密钥

最近更新：2026-11-16

用户登录成功后，后续请求怎样让服务端识别用户，而不必每次重新提交密码？本篇理解令牌、签名和密钥，再用独立 Python 示例观察签发和验证；不编写 FastAPI 路由。

## 已有基础与本次范围

承接[密码哈希与验证](01-密码哈希与验证.md)和[假哈希与登录失败](02-假哈希与登录失败.md)：服务端找到用户并验证密码后，才能判断登录是否成功。本次认识登录成功后的访问令牌，以及签名如何帮助服务端识别内容被修改。

## 登录后用令牌识别用户

Memory 在登录成功后返回访问令牌（access token）。前端调用需要登录的接口时，把令牌放在请求头：

```http
Authorization: Bearer <登录后获得的令牌>
```

服务端验证令牌，再识别当前用户。`Bearer` 是携带令牌访问的一种方式；有效令牌如果被别人拿到，也可能被用来冒充持有者，因此需要保护令牌。

本项目使用签名 JWT，其中有两项信息：

| 字段 | 在 Memory 中的作用 |
|---|---|
| `sub` | 令牌的主体，保存用户 ID |
| `exp` | 过期时间；本项目签发的令牌有效期为 30 分钟 |

服务端验证签名和过期时间，并根据 `sub` 查找用户。用户不存在时，即使令牌签名有效，也不能完成认证。准确的接口约定见[共同接口契约](../../API.md)。

## 签名怎样识别修改

当前先以使用同一个服务端秘密密钥进行签发与验证的方式理解。`SECRET_KEY` 是服务端秘密配置，不是用户密码。

```text
签发：令牌内容 A + SECRET_KEY → 生成签名 A → 交给前端
验证：收到内容 A + 签名 A → 使用 SECRET_KEY 验证 → 签名匹配
```

签名是与内容和密钥相关的校验信息。服务端收到令牌后，使用自己配置的密钥验证签名；签名匹配后还要检查过期时间和用户是否存在。签名不匹配时，服务端拒绝认证。

如果有人只把令牌中的用户 ID 从 A 改成 B，仍保留原来的签名 A，服务端验证时会发现内容与签名不匹配；不知道密钥的人不能仅靠修改内容生成对应的新签名。

### `jwt.decode()` 没有传入 `claims`，为什么内容改动会导致验证失败？

`jwt.encode(claims, signing_key, algorithm="HS256")` 接收要放入令牌的内容、密钥和签名算法。签发后，得到的 `token` 字符串包含令牌头、内容和签名；因此 `jwt.decode(token, signing_key, algorithms=["HS256"])` 不需要再次单独传入 `claims`，它会从收到的 `token` 中取出这些部分。

以本篇示例使用的 `HS256` 为例，签名的计算输入是**编码后的令牌头和内容**，并使用签名密钥。令牌头、内容和签名是有关联的，而不是三段互不相关的文本：

```text
签发：编码后的头 + "." + 编码后的内容 A + 密钥 → 签名 A
验证：编码后的头 + "." + 收到的内容 A + 密钥 → 验证是否与签名 A 匹配
```

如果收到的内容改成 B，而令牌仍带着签名 A，即使算法和密钥未变，基于当前头和内容的验证也无法与原签名匹配。使用密钥为内容 B 重新签发，会生成与新内容匹配的签名；这也是密钥不能泄露的原因。

**签名不等于加密。** 本篇使用的签名 JWT 内容经过编码，可以被读取；密钥用于生成和验证签名，不是用来解密内容。因此不能在其中放原始密码、密码哈希或其他不应公开的信息。

## 密钥泄露意味着什么

如果使用同一个密钥签名和验证，那么拿到该密钥的人可以为修改后的内容重新生成签名，而不只是更改旧令牌的 `sub`。如果伪造令牌的签名有效、未过期，且其中的用户 ID 对应当前版本中存在的用户，服务端可能把请求识别为该用户。

响应泄露时，应更换泄露的密钥，并让服务端停止接受旧密钥。旧令牌的签名由旧密钥生成；服务端改用新密钥验证时，计算出的验证结果与旧签名不匹配，因此拒绝令牌。**失败发生在签名验证，不是因为无法解密令牌内容。** 原本正常登录的用户也需要重新登录；如果仍允许旧密钥验证，持有旧密钥的人仍可能伪造能被接受的令牌。

项目约定从环境变量提供密钥；缺少密钥时启动应明确失败，不在每次启动时悄悄生成新密钥。v1 和 v2 使用独立密钥；某版泄露时只更换该版密钥，不把密钥、令牌或真实密码写入仓库、文档或日志。

## 用 PyJWT 观察签发与验证

下面先观察正常路径，不连接用户存储。本项目环境已经配置 PyJWT；示例中的 `HS256` 是本次观察签名所用的算法，使用同一把密钥签发和验证。以下第一段是独立示例；后两段是依次续接的片段，复现时在同一文件中按顺序运行，或参考[学习者练习](../practice/jwt_signature.py)。

```python
import secrets

import jwt

signing_key = secrets.token_bytes(32)
claims = {"sub": "reader-123"}

token = jwt.encode(claims, signing_key, algorithm="HS256")
verified_claims = jwt.decode(token, signing_key, algorithms=["HS256"])

print("令牌的类型：", type(token).__name__)
print("验证后的内容：", verified_claims)
```

输出：

```text
令牌的类型： str
验证后的内容： {'sub': 'reader-123'}
```

- `secrets.token_bytes(32)` 生成 32 字节的随机值，供这次**独立示例**临时作为密钥；同一次运行中，签发和验证使用同一个 `signing_key`。每次重新运行都会生成新的密钥，不能拿这个方式代替正式项目稳定的环境配置。
- `claims` 是准备放入令牌的字典；`sub` 的示例值 `reader-123` 只是用于观察的字符串，不是已经存在的用户。
- `jwt.encode(内容, 密钥, algorithm="HS256")` 根据内容与密钥生成签名 JWT 字符串。
- `jwt.decode(令牌, 密钥, algorithms=["HS256"])` 验证签名并返回令牌内容。`algorithms` 由服务端明确列出允许的算法，不根据未经验证的令牌内容临时决定。

### 为什么签发用 `algorithm="HS256"`，验证用 `algorithms=["HS256"]`？

签发一张令牌时，选择**一个**算法生成签名，所以 `jwt.encode()` 的 `algorithm` 是单数，示例传入字符串 `"HS256"`。验证时，服务端先声明允许接受哪些算法；`jwt.decode()` 的 `algorithms` 是复数，示例传入只含一个元素的列表 `["HS256"]`。

验证时，PyJWT 检查令牌头中声明的算法是否在允许列表中，再使用对应算法和密钥验证签名。允许列表不是要求一张令牌使用多个算法；算法被允许也不代表签名一定有效。其他系统可以按需要配置多个允许的算法，但必须同时正确管理各算法对应的密钥，不能随意混用不同类型的算法。服务端的允许列表应来自可信配置，不由客户端提交的令牌决定。

`encode` 在本例中是编码并签名，`decode` 是验证签名并解码；这里没有对令牌内容加密或解密。

这个例子没有设置 `exp`，也没有查询用户，所以只能观察签名验证与内容返回，不能证明完整登录或认证已实现。后续再学习过期、查找用户和失败路径。可以在本地打印使用临时密钥和示例数据生成的练习令牌，观察它的格式。

## 动手：签发并验证一张令牌（L1）

在 `practice/jwt_signature.py` 中，参考上方示例完成：用 `secrets.token_bytes(32)` 为本次练习生成临时密钥，将 `{"sub": "user-1"}` 签发为 JWT，再用同一把密钥验证并打印返回的字典。

在 `fastapi-exercise/backend/memory` 目录运行：

```bash
uv run --frozen --no-sync python practice/jwt_signature.py
```

预期输出包含 `{'sub': 'user-1'}`。完成后告诉 AI，由 AI 读取代码并运行检查。仅用于练习的临时密钥由程序自行生成；可以打印示例令牌以观察格式。

## 观察：只修改内容会发生什么

前面的签名 JWT 字符串由三个部分组成，用 `.` 连接：

```text
令牌头.内容.签名
```

令牌头记录签名算法等信息；内容包含 `sub` 等信息；签名用于验证令牌头和内容是否与签发时一致。前两部分经过 Base64URL 编码，**编码不是加密**。下面只需知道：修改后的内容也要编码成这个格式，才能放回令牌。

假设变量 `token` 是上一个示例中由 `signing_key` 签发的令牌。在同一文件中接着写：

```python
import base64

# 将原令牌拆成三段。
header, payload, signature = token.split(".")

# 把新的 JSON 内容编码成 JWT 内容段使用的格式。
new_payload = base64.urlsafe_b64encode(b'{"sub":"user-2"}')
new_payload = new_payload.rstrip(b"=").decode("ascii")

# 保留原令牌的头和签名，只替换内容。
tampered_token = f"{header}.{new_payload}.{signature}"

try:
    jwt.decode(tampered_token, signing_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("修改后的令牌：签名验证失败")
```

`split(".")` 按点号拆分原令牌；`urlsafe_b64encode()` 将示例 JSON 的字节编码，`rstrip(b"=")` 去掉这种格式末尾的填充符，`decode("ascii")` 把编码结果变成字符串。这些操作只为构造观察数据，实际登录接口不需要手动拆装令牌。

`jwt.decode()` 发现内容与原签名不匹配时，会抛出 `jwt.InvalidSignatureError`。这里用 `try/except` 捕获这个异常，才能打印观察结果；这不是返回了 `False`。如果没有捕获，程序会显示异常并停止。

### 动手：观察签名不匹配（L2）

在 [jwt_signature.py](../practice/jwt_signature.py) 的正常验证后，参考上面的片段构造内容为 `{"sub":"user-2"}`、仍保留原签名的令牌，并观察验证结果。运行方式与上一节相同；可以在本地打印示例令牌以观察格式。

本片段只观察签名失配；`exp`、用户查询及真实接口的错误响应仍留到后续学习。

## 观察：密钥泄露与更换密钥

上一节只修改了内容，仍使用原签名，所以验证失败。如果有人拿到了 `signing_key`，就可以用新内容**重新生成签名**；服务端仍使用这把密钥验证时，无法仅靠签名判断令牌是谁签发的。

下面的片段接在前面的 `jwt_signature.py` 中，使用前面已导入的 `secrets`、`jwt` 和同一个临时 `signing_key` 模拟密钥泄露；`user-2` 仍只是示例字符串，不代表真实用户：

```python
# 模拟持有签名密钥的人，为另一个示例用户 ID 重新签发令牌。
forged_token = jwt.encode({"sub": "user-2"}, signing_key, algorithm="HS256")
forged_claims = jwt.decode(forged_token, signing_key, algorithms=["HS256"])
print("原密钥验证新令牌：", forged_claims)

# 模拟服务端更换密钥，并停止使用旧密钥验证。
new_key = secrets.token_bytes(32)
try:
    jwt.decode(forged_token, new_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("更换密钥后验证旧令牌：签名验证失败")
```

输出：

```text
原密钥验证新令牌： {'sub': 'user-2'}
更换密钥后验证旧令牌：签名验证失败
```

第一次验证通过，说明新令牌与旧密钥的签名匹配；本片段没有过期时间或用户存储，不能据此说真实登录已成功。第二次用新密钥验证旧密钥签发的令牌，签名不匹配。实际服务更换密钥后，原本合法的旧令牌也不能再用，需要重新登录；如果服务端继续接受旧密钥，持有旧密钥的人仍可能伪造被接受的令牌。

### 动手：观察密钥泄露与更换（L2）

在 [jwt_signature.py](../practice/jwt_signature.py) 中继续：先用现有 `signing_key` 为 `{"sub": "user-2"}` 签发新令牌，并用它验证；再生成 `new_key`，用新密钥验证该令牌并捕获签名异常。沿用前面的运行命令；可以打印由临时密钥生成的示例令牌。

## 资料

- [FastAPI 官方教程：JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#about-jwt)
- [PyJWT 官方文档：HS256 的签发与验证](https://pyjwt.readthedocs.io/en/stable/usage.html#encoding-decoding-tokens-with-hs256)
- [PyJWT 官方 API：`encode` 与 `decode` 参数](https://pyjwt.readthedocs.io/en/stable/api.html)
- [JWS 标准 RFC 7515：签名输入与紧凑格式](https://www.rfc-editor.org/rfc/rfc7515.html#section-3.1)
- [JWA 标准 RFC 7518：HS256 的计算与验证](https://www.rfc-editor.org/rfc/rfc7518.html#section-3.2)
- [JWT 标准 RFC 7519：主体与过期时间](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1)
