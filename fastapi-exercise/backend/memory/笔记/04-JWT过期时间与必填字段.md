# Memory 04：JWT 过期时间与必填字段

最近更新：2026-11-23

签名验证通过只代表令牌没被篡改（见 [第 3 篇](03-JWT签名与密钥.md)），不代表它现在还有效。本篇讲清 `exp` 与 `expires_in` 的分工，以及 PyJWT 的默认过期校验与 `require` 必填校验。

---

## 1. `exp` 和 `expires_in` 的区别

登录响应要告诉客户端令牌还能用多久，服务端验签时则要判断截止时刻到了没有。两者源自同一有效期配置，但位置与含义不同：

| 字段 | 所在位置 | 含义 | 谁负责使用 |
|---|---|---|---|
| `expires_in` | 登录响应 JSON | 有效时长（秒），本项目为 `1800` | 客户端估算刷新/重登时机 |
| `exp` | JWT Payload（受签名保护） | 到期截止时刻（Unix 时间戳） | 服务端 `jwt.decode()` 校验是否过期 |

以 10:00 UTC 签发、有效期 30 分钟为例：

```text
签发时刻 10:00 UTC
  ├─ expires_in = 1800    -> 响应体告知客户端“有效 1800 秒”
  └─ exp        = 10:30   -> 写入 JWT 签名内，验签时与当前时间比对
```

> **核心边界**：`jwt.decode()` 从不读取 `expires_in`，只认令牌内受签名保护的 `exp`。签发时必须由同一份时长配置同时算出 `exp` 与 `expires_in`，避免客户端认知与服务端实际过期时间漂移。

---

## 2. 默认过期检查 vs `require` 必填检查

PyJWT 的默认行为容易踩坑：**如果令牌里带了 `exp`，默认会自动检查是否过期；但如果令牌里压根没带 `exp`，默认不会报错。**

要强制令牌必须携带指定声明，必须显式传入 `options={"require": [...]}`：

| 检查项 | 回答的问题 | 不能替代什么 |
|---|---|---|
| `options={"require": ["exp"]}` | 令牌里有没有提供 `exp`？ | 不替代时间是否过期的比较 |
| PyJWT 默认过期验证 | 已提供的 `exp` 是否已到截止时刻？ | 不会自动把 `exp` 设为必填 |

### 为什么用 `sub` 和 `exp` 这两个字段名？

`sub`（主体，本项目存字符串用户 ID）和 `exp`（过期时刻）是 RFC 7519 定义的标准声明名。标准本身不强制所有 JWT 都带上它们，但 [Memory 认证方案](../../API.md#2-认证与隔离) 要求二者缺一不可，因此正式验签时同时写：

```python
options={"require": ["sub", "exp"]}
```

自定义的 `user_id`、`expires_at` 虽然能放进 Payload，但 PyJWT 不会把 `expires_at` 当成标准过期声明，也不会自动触发过期检查。

---

## 3. 签发与三种 `exp` 场景对照

PyJWT 签发时会自动把带时区的 `datetime` 转成整数 Unix 时间戳：

```python
import secrets
from datetime import UTC, datetime, timedelta

import jwt

signing_key = secrets.token_bytes(32)
expires_at = datetime.now(UTC) + timedelta(minutes=30)
token = jwt.encode({"sub": "user-1", "exp": expires_at}, signing_key, algorithm="HS256")

verified = jwt.decode(
    token,
    signing_key,
    algorithms=["HS256"],
    options={"require": ["sub", "exp"]},
)
print(verified)
# {'sub': 'user-1', 'exp': 1795400000}（具体时间戳随当前时刻变化）
```

用同一把密钥签发三张仅 `exp` 不同的令牌，能把“必填校验”和“过期校验”彻底分开观察：

| 令牌 `exp` 设置 | 默认 `jwt.decode()` | 带 `options={"require": ["exp"]}` |
|---|---|---|
| 当前时刻 + 30 分钟 | 通过，返回声明字典 | 通过，返回声明字典 |
| 当前时刻 - 1 分钟 | 抛出 `jwt.ExpiredSignatureError` | 抛出 `jwt.ExpiredSignatureError` |
| 省略 `exp` 字段 | **通过**（仅返回 `{"sub": ...}`） | 抛出 `jwt.MissingRequiredClaimError` |

验签拿到 `sub` 后如何核对当前用户，见 [第 5 篇](05-JWT主体与当前用户.md)。

---

## 对应脚本与资料

- 练习脚本：[04_jwt_expiration.py](../practice/04_jwt_expiration.py)（在 `fastapi-exercise/backend/memory/` 运行 `uv run python practice/04_jwt_expiration.py`）
- 参考：[RFC 7519 §4：JWT Claims](https://www.rfc-editor.org/rfc/rfc7519.html#section-4) · [PyJWT 2.15.1：过期时间 `exp`](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#expiration-time-claim-exp) · [PyJWT 2.15.1：必填声明 `require`](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims)
