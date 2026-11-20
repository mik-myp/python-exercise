# Memory 内存版 03：JWT 签名与密钥

最近更新：2026-11-20

登录已经验证过密码，后续请求怎样表明自己是谁？本篇用 JWT（JSON Web Token，JSON Web 令牌）承载已签名的声明，从正常签发与验证开始，再看修改内容、泄露密钥和更换密钥分别改变了什么。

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

头记录算法等信息，内容放置声明，本篇用 `sub` 表示用户 ID。签名依据编码后的头、内容和服务端密钥生成；验证方重新计算并比较，借此发现令牌是否被改动。头和内容使用 Base64URL 编码，任何持有令牌的人都能解码，因此签名不等于加密，也不适合存放原始密码、密码哈希等不应公开的信息。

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

这段代码经历三种数据形态，调用时要核对传入的是哪一种：

| 变量 | 形状 | 当前作用 |
|---|---|---|
| `claims` | Python 字典 | 准备签发的声明 |
| `token` | 字符串 | `encode()` 编码并签名后的令牌 |
| `verified_claims` | Python 字典 | `decode()` 验证成功后可用的声明 |

`decode()` 接收令牌字符串，不是原来的 claims 字典。它在服务端允许的算法范围内验证签名，再返回内容；`reader-123` 只是示例 ID，输出这个值不代表账号存在或拥有资源权限。

`HS256` 使用同一把秘密密钥签发和验证。`secrets.token_bytes(32)` 为这次独立运行生成临时密钥；它不是用户密码。应用需要跨启动使用的稳定密钥，见[第 6 篇](06-从环境变量读取签名密钥.md)。

### 为什么一个参数是 `algorithm`，另一个是 `algorithms`

签发时用 `algorithm="HS256"` 选择一个算法；验证时用 `algorithms=["HS256"]` 给出服务端允许的算法列表。单元素列表就是允许范围。PyJWT 会先确认令牌声明的算法在该范围内，再验证签名；算法被允许不代表签名正确。允许列表必须来自服务端配置，不能照收件令牌的头动态决定。

## 签名怎样识别修改

`decode()` 不需要再次传入原来的 `claims`，因为令牌已经带着头、内容和签名。

以 HS256 为例，签名计算使用密钥，以及令牌中**原样编码的头、点号和内容**。可按下面的关系理解：

```text
签发：编码后的头 + "." + 编码后的内容 A → 用密钥计算签名 A
验证：收到的头   + "." + 收到的内容     → 用同一密钥计算并比较签名
```

如果把内容 A 改成 B，却保留签名 A，验证时会按“收到的头 + 收到的内容”重新计算，结果与旧签名不一致。服务端不必保留签发时的 `claims` 再逐字段比较。签名通过只证明签名对应当前令牌内容；有效期、用户是否仍存在和资源权限仍是后续检查。

下面续接正常路径中的 `token`、`signing_key` 和 `jwt`，只改变内容段，保留原头与签名，以隔离观察验签失败：

1. `split(".")` 分开三段；新 JSON 用 `urlsafe_b64encode()` 编码，`rstrip(b"=")` 去掉 JWT 段末尾省略的填充。
2. 把新内容与原头、原签名拼成 `tampered_token`，并直接解码内容段，观察没有密钥仍能读到什么。
3. 再把整个令牌交给 `jwt.decode()`，观察能读出内容与能通过验证为何是不同结果。

Base64URL 解码前需恢复填充，`(-len(received_payload)) % 4` 计算要补的 `=` 个数，使长度成为 4 的倍数；这是编码格式处理，不是签名验证。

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

第一行直接还原内容段，不需要签名密钥，说明令牌内容并不保密。第二行来自 `jwt.decode()` 检查失败后抛出的 `InvalidSignatureError`。应用可以读取未验证内容用于诊断，但不能据此建立身份或做授权决定；只有经过验证的声明才可进入后续认证逻辑。

## 密钥泄露与更换改变了什么

持有 HS256 密钥的人，可以为新内容重新签名。服务端仅凭正确签名，无法区分它是本服务正常签发的，还是密钥持有者伪造的。

下表中的“通过”只指本篇的签名验证。完整认证还需要过期检查、必填字段检查和当前用户查找。

| 收到的令牌 | 验证用的密钥 | 签名结果及原因 |
|---|---|---|
| 原内容、原签名 | 原密钥 | 通过：内容与签名匹配 |
| 改内容、保留原签名 | 原密钥 | 失败：内容变了，签名未变 |
| 用泄露的原密钥为新内容重新签名 | 原密钥 | 通过：新签名也与该密钥匹配 |
| 由原密钥签发的令牌 | 新密钥 | 失败：验证密钥改变 |

密钥泄露后，持有密钥的人可以签出任意声明；签名算法无法区分服务端与攻击者。更换该版密钥并停止接受旧密钥后，旧令牌会在签名验证时失败，正常用户也需要重新登录。若验证端仍接受泄露的密钥，伪造令牌仍可能通过签名检查；这与令牌内容是否可读是两回事。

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
