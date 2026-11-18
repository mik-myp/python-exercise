# Memory 内存版 03：JWT 签名与密钥

最近更新：2026-11-18

登录已经验证过密码，后续请求怎样表明自己是谁？本篇从一张令牌的正常签发与验证开始，再看修改内容、泄露密钥和更换密钥分别改变了什么。

承接[密码哈希](01-密码哈希与验证.md)与[登录判断](02-假哈希与登录失败.md)，需要 Python 字符串、字典和函数调用。这里只观察签名，过期检查与用户查找分别在[第 4 篇](04-JWT过期时间与必填字段.md)和[第 5 篇](05-JWT主体与当前用户.md)。

## 登录后交给前端的是什么

Memory 登录成功后返回访问令牌（access token）。前端调用需要登录的接口时携带它：

```http
Authorization: Bearer <登录后获得的令牌>
```

`Bearer` 表示凭持有的令牌访问。别人拿到有效令牌，也可能使用它，所以要保护令牌。

本项目使用**签名 JWT**。它是一段由三个部分组成的字符串：

```text
编码后的头.编码后的内容.签名
```

头记录算法等信息；内容是若干字段，本篇先用 `sub` 表示用户 ID；签名把前两段与服务端密钥关联起来，使服务端能够发现内容被修改。前两段的 Base64URL **编码可以还原，不是加密**，不能放原始密码、密码哈希等不应公开的信息。

## 用 PyJWT 观察正常路径

在 [Memory 环境](../README.md#目录入口)中使用锁定的 PyJWT 2.15.1。以下是独立示例，不连接用户存储：

```python
import secrets

import jwt

signing_key = secrets.token_bytes(32)
claims = {"sub": "reader-123"}

token = jwt.encode(claims, signing_key, algorithm="HS256")
verified_claims = jwt.decode(token, signing_key, algorithms=["HS256"])

print(type(token).__name__)
print(verified_claims)
```

输出：

```text
str
{'sub': 'reader-123'}
```

`claims` 是要放入令牌内容的字典。`encode()` 编码并签名，返回令牌字符串；`decode()` 验证签名并解码，成功后返回内容字典。`reader-123` 只是观察用的字符串，验证成功不说明这个用户真的存在。

`HS256` 使用同一把秘密密钥签发和验证。`secrets.token_bytes(32)` 为这次独立运行生成临时密钥；它不是用户密码。应用需要跨启动使用的稳定密钥，见[第 6 篇](06-从环境变量读取签名密钥.md)。

### 为什么一个参数是 `algorithm`，另一个是 `algorithms`

签发时选一个算法，传入 `algorithm="HS256"`。验证时声明服务端允许的算法列表，传入 `algorithms=["HS256"]`。只有一个元素的列表也仍是允许列表，并不要求一张令牌同时使用多个算法。

PyJWT 先检查头中声明的算法是否被允许，再验证签名。**算法被允许不等于签名有效。** 允许列表来自服务端可信配置，不能由收到的令牌决定。

## 签名怎样识别修改

`decode()` 不需要再次传入原来的 `claims`，因为令牌已经带着头、内容和签名。

以 HS256 为例，签名计算使用密钥，以及令牌中**原样编码的头、点号和内容**。可按下面的关系理解：

```text
签发：编码后的头 + "." + 编码后的内容 A → 用密钥计算签名 A
验证：收到的头   + "." + 收到的内容     → 用同一密钥计算并比较签名
```

如果把内容 A 改成 B，却保留签名 A，重新计算的签名就不匹配。这一步检查的是内容与签名的对应关系，服务端不需要保存一份原始 `claims` 来逐字段对照。

下面的片段续接正常路径，沿用 `token`、`signing_key` 和 `jwt`。用 `split(".")` 拆开原令牌，用 `urlsafe_b64encode()` 编码新的 JSON 内容，再用 `rstrip(b"=")` 去掉末尾的填充。拼接时保留原头和原签名。

JWT 的 Base64URL 段省略末尾的填充 `=`。从修改后的令牌读回内容时，用 `(-len(received_payload)) % 4` 算出需要补几个 `=`，使长度为 4 的倍数，再用 `urlsafe_b64decode()` 还原 JSON 字节。

```python
import base64

header, _, signature = token.split(".")
new_payload = base64.urlsafe_b64encode(b'{"sub":"user-2"}')
new_payload = new_payload.rstrip(b"=").decode("ascii")
tampered_token = f"{header}.{new_payload}.{signature}"

received_payload = tampered_token.split(".")[1]
padding_length = (-len(received_payload)) % 4
padded_payload = received_payload + "=" * padding_length
payload_bytes = base64.urlsafe_b64decode(padded_payload)
print("读出的 JSON：", payload_bytes.decode("utf-8"))

try:
    jwt.decode(tampered_token, signing_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("修改后的令牌：签名验证失败")
```

预期依次看到两行。

```text
读出的 JSON： {"sub":"user-2"}
修改后的令牌：签名验证失败
```

第一行直接还原收到的内容段，用不到签名密钥。签名与内容不匹配时，`jwt.decode()` 抛出 `InvalidSignatureError`，进入 `except` 分支打印第二行。服务端只有在验证成功后才信任令牌内容。

## 密钥泄露与更换改变了什么

持有 HS256 密钥的人，可以为新内容重新签名。服务端仅凭正确签名，无法区分它是本服务正常签发的，还是密钥持有者伪造的。

下表中的“通过”只指本篇的签名验证。完整认证还需要过期检查、必填字段检查和当前用户查找。

| 收到的令牌 | 验证用的密钥 | 签名结果及原因 |
|---|---|---|
| 原内容、原签名 | 原密钥 | 通过：内容与签名匹配 |
| 改内容、保留原签名 | 原密钥 | 失败：内容变了，签名未变 |
| 用泄露的原密钥为新内容重新签名 | 原密钥 | 通过：新签名也与该密钥匹配 |
| 由原密钥签发的令牌 | 新密钥 | 失败：验证密钥改变 |

密钥泄露后，应更换该版密钥，并停止接受旧密钥；正常用户持有的旧令牌也需要重新登录。失败发生在**签名验证**，令牌内容仍能被读取。只要服务端还接受泄露的旧密钥，攻击者就仍可能伪造签名有效的令牌。

## 动手：预测签名验证能否通过

在 [03_jwt_signature.py](../practice/03_jwt_signature.py) 中用临时密钥和示例 `sub` 做三组对照：

1. **正常签发与验证（L1）。** 用同一把密钥签发和验证，观察 `jwt.decode()` 返回的内容字典。
2. **只修改内容（L2）。** 参照本篇的续接片段，只替换内容段，保留原头和原签名。验证应抛出 `jwt.InvalidSignatureError`。
3. **重新签发与更换密钥（L2）。** 用原密钥为改变后的示例内容正常签发一张令牌。用原密钥验证应拿到新的 `sub`；改用另一把密钥验证同一张令牌，应抛出 `jwt.InvalidSignatureError`。

回查时先预测每一步的结果，再解释改变的是内容、签名还是密钥，以及签名验证失败是否等于内容无法读取。不必为复习重新抄写脚本。

在 Memory 目录运行：

```bash
uv run --frozen --no-sync python practice/03_jwt_signature.py
```

脚本使用临时密钥和示例用户 ID，可以在本地打印示例令牌观察格式。本篇没有 `exp`，也没有用户存储，因此输出内容字典不代表完整认证成功。具体掌握状态见[学习背景](../../../../学习背景.md)。

## 资料

- [PyJWT 2.15.1：HS256 的签发与验证](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#encoding-decoding-tokens-with-hs256)与 [API 参数](https://pyjwt.readthedocs.io/en/2.15.1/api.html)
- [JWS 标准 RFC 7515：签名输入与紧凑格式](https://www.rfc-editor.org/rfc/rfc7515.html#section-3.1)与[无填充 Base64URL 的编解码](https://www.rfc-editor.org/rfc/rfc7515.html#appendix-C)
- [JWA 标准 RFC 7518：HS256 的计算与验证](https://www.rfc-editor.org/rfc/rfc7518.html#section-3.2)
- [FastAPI：JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#about-jwt)
