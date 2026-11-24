# Memory 03：JWT 签名与密钥

最近更新：2026-11-23

登录校验完密码后，服务端签发 **JWT（JSON Web Token）** 作为访问令牌，客户端在后续请求头携带：

```http
Authorization: Bearer <access_token>
```

> **安全前提**：`Bearer` 意为“持票即有效”。任何人拿到有效令牌都能冒充对应用户，因此令牌本身必须妥善保管。

---

## 1. JWT 长什么样？为什么签名不等于加密

签名型 JWT 是由点号 `.` 拼接的三段字符串：

```text
Base64URL(Header) . Base64URL(Payload) . Signature
```

- **Header**：声明令牌类型与签名算法（如 `{"alg": "HS256", "typ": "JWT"}`）。
- **Payload**：业务声明（Claims），本项目用 `sub` 存用户 ID。
- **Signature**：用服务端密钥对 `Header.Payload` 计算出的签名，用于防篡改。

**核心边界**：Header 和 Payload 只是 **Base64URL 编码**，不是加密。任何拿到令牌的人不需要密钥就能解码看到明文，因此 **绝不能把原始密码、密码哈希等敏感信息放进 Payload**。

---

## 2. 签发与验签（PyJWT）

`HS256` 是对称签名算法（HMAC-SHA256）：签发和验签共用同一把密钥。

```python
import secrets
import jwt

# 示例用随机 32 字节密钥；正式应用须用跨重启稳定的环境变量密钥（见第 6 篇）
signing_key = secrets.token_bytes(32)
claims = {"sub": "reader-123"}

# dict -> 编码并签名后的 str
token = jwt.encode(claims, signing_key, algorithm="HS256")

# str -> 验签通过后还原为 dict
verified_claims = jwt.decode(token, signing_key, algorithms=["HS256"])

print(type(token).__name__, verified_claims)
# str {'sub': 'reader-123'}
```

### 为什么签发是 `algorithm`，验签是 `algorithms`（复数）？

- 签发时，服务端只需指定 **1 个** 算法：`algorithm="HS256"`。
- 验签时，服务端必须明确 **允许的算法白名单**：`algorithms=["HS256"]`。

PyJWT 会先核对令牌头里的 `alg` 是否在白名单内，再验签。**绝不能从收到的令牌头动态读取算法传给 `decode()`**，否则攻击者可能篡改算法（如降级为 `none`）绕过校验。

---

## 3. 验签原理：如何发现内容被篡改

验签时不需要把原始 `claims` 存进数据库，因为签名直接绑定了令牌里自带的编码文本：

```text
签发：HMAC_SHA256(key, Base64URL(Header) + "." + Base64URL(Payload_A)) -> Sig_A
验签：HMAC_SHA256(key, 收到的 Header      + "." + 收到的 Payload     ) == Sig_A ?
```

一旦有人把 Payload 改成了 B 却沿用旧签名 A，服务端重算出的签名对不上，立刻报错拒绝。

下面的代码验证一件事：**“能解码读出内容”和“通过签名验证”完全是两回事**。

```python
import base64

# 1. 保留原 Header 和 Signature，只把 Payload 换成 {"sub": "user-2"}
header, _, signature = token.split(".")
new_payload = base64.urlsafe_b64encode(b'{"sub":"user-2"}').rstrip(b"=").decode("ascii")
tampered_token = f"{header}.{new_payload}.{signature}"

# 2. 不需要密钥，补齐 Base64URL 省略的 '=' 填充就能直接读出篡改后的明文
received_payload = tampered_token.split(".")[1]
padded = received_payload + "=" * (-len(received_payload) % 4)
print("直接解码：", base64.urlsafe_b64decode(padded).decode("utf-8"))
# 直接解码： {"sub":"user-2"}

# 3. 交给 jwt.decode() 验签 -> 立即抛出 InvalidSignatureError
try:
    jwt.decode(tampered_token, signing_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("验签失败：签名与当前内容不匹配")
```

> **开发底线**：未验签前解码出的内容只能用于排错诊断，绝不能用来识别身份或做权限判断。

---

## 4. 密钥泄露与轮换会发生什么

由于 `HS256` 签发与验签共用一把密钥，**谁拿到密钥，谁就能签出合法令牌**——算法无法区分签名是服务端还是攻击者算出来的。

| 收到的令牌 | 验签密钥 | 验签结果 | 原因 |
|---|---|---|---|
| 原内容 + 原签名 | 原密钥 | 通过 | 内容与签名匹配 |
| 改内容 + 原签名 | 原密钥 | 失败 | 重算签名不匹配 |
| 攻击者用泄露的原密钥重签 | 原密钥 | **通过** | 签名在数学上完全合法 |
| 旧密钥签发的令牌 | 轮换后的新密钥 | 失败 | 密钥变更，旧令牌整体作废 |

因此密钥一旦泄露，必须**立即更换密钥并停用旧密钥**；代价是所有已登录用户的旧令牌同时失效，需要重新登录。

---

## 5. 签名通过 ≠ 完整认证

本篇只覆盖了签名校验。生产接口的完整认证还依赖后续三步：

1. **过期与必填校验**：检查 `exp` 与 `sub`（见 [第 4 篇](04-JWT过期时间与必填字段.md)）。
2. **用户存在性核对**：拿验签后的 `sub` 查用户存储，确认账号仍有效（见 [第 5 篇](05-JWT主体与当前用户.md)）。
3. **稳定密钥配置**：通过环境变量注入 `SECRET_KEY`（见 [第 6 篇](06-从环境变量读取签名密钥.md)）。

---

## 对应脚本与资料

- 练习脚本：[03_jwt_signature.py](../practice/03_jwt_signature.py)（在 `fastapi-exercise/backend/memory/` 运行 `uv run python practice/03_jwt_signature.py`）
- 参考：[PyJWT 2.15.1 HS256 用法](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#encoding-decoding-tokens-with-hs256) · [RFC 7515 (JWS)](https://www.rfc-editor.org/rfc/rfc7515.html#section-3.1) · [RFC 7518 (HS256)](https://www.rfc-editor.org/rfc/rfc7518.html#section-3.2) · [FastAPI JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#about-jwt)
