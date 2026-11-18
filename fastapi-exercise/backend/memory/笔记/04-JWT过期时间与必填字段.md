# Memory 内存版 04：JWT 过期时间与必填字段

最近更新：2026-11-17

承接 [JWT 签名与密钥](03-JWT签名与密钥.md)：签名匹配说明令牌内容通过了签名验证，但一张内容完好的令牌也会到期。本篇用独立 Python 脚本观察 `exp` 的时间检查与必填检查，暂不接入路由或用户存储。

## `exp` 和 `expires_in` 表示什么？

- `exp` 放在 JWT 内容里，表示**到期时刻**。例如 10:00 UTC 签发、有效期为 30 分钟，到期时刻就是 10:30 UTC。PyJWT 将该时刻编码为 Unix 时间戳，即距离 1970-01-01 00:00:00 UTC 的秒数；按默认规则，到达该时刻就算过期。
- `expires_in` 是 [Memory 登录响应](../../API.md#accesstoken)中的**有效时长**，30 分钟写为 `1800` 秒。服务端验证过期时读取签名覆盖的 `exp`。

## 默认检查和必填检查分别解决什么

PyJWT 的默认规则是：**有 `exp` 就检查是否到期，没 `exp` 不因此拒绝。** 应用若要求每张令牌都有到期时刻，还需要 `options={"require": ["exp"]}`。

`require` 管“必须提供”，默认过期检查管“提供的值是否已到期”。它们配合使用，不能互相代替；要求有字段也不等于值满足全部业务要求。

### 字段名来自哪里

JWT 标准为常见信息约定了名字：`sub` 是主体，在 Memory 中放字符串用户 ID；`exp` 是过期时间。标准没有要求所有用途的 JWT 都必须有这两项；[Memory 的认证方案](../../API.md#2-认证与隔离)要求两项，因此应用验证时使用 `options={"require": ["sub", "exp"]}`。

自定义字段可以存在，例如 `user_id`、`expires_at`。但 PyJWT 不会自动把它们当作 `sub`、`exp`，只写 `expires_at` 不能触发内置过期检查。如何用 `sub` 查用户，见[下一篇](05-JWT主体与当前用户.md)。

## 用 PyJWT 观察到期与缺少字段

在 [Memory v1 配置的 Python 环境](../README.md#目录入口)中使用锁定的 PyJWT 2.15.1。下面是独立示例，使用临时密钥签发一张 30 分钟后过期的令牌。`datetime.now(UTC)` 取当前 UTC 时刻，`timedelta(minutes=30)` 表示 30 分钟。PyJWT 签发时会把带时区的 `exp` 时刻转换成整数时间戳。

```python
import secrets
from datetime import UTC, datetime, timedelta

import jwt

signing_key = secrets.token_bytes(32)
expires_at = datetime.now(UTC) + timedelta(minutes=30)
claims = {"sub": "user-1", "exp": expires_at}

token = jwt.encode(claims, signing_key, algorithm="HS256")
verified_claims = jwt.decode(
    token,
    signing_key,
    algorithms=["HS256"],
    options={"require": ["exp"]},
)
print(verified_claims)
```

立刻运行会得到一个字典：`sub` 是 `"user-1"`，`exp` 是随签发时刻变化的整数。这里仅把 `exp` 设为必填，以便单独观察时效。

### 对照练习：三张令牌（L2）

在 [04_jwt_expiration.py](../practice/04_jwt_expiration.py) 中，用同一把临时密钥和同一个示例 `sub` 签发三张令牌，只改变 `exp`。用过去的时刻即可观察过期，无须等待。第三张令牌签发一次，分别用默认配置和要求 `exp` 的配置验证。

| `exp` 的设置 | `jwt.decode()` 的预期结果 |
|---|---|
| 当前时刻加 30 分钟 | 要求 `exp`：返回含 `sub` 和 `exp` 的字典 |
| 当前时刻减 1 分钟 | 要求 `exp`：抛出 `jwt.ExpiredSignatureError`，表示到期 |
| 省略 `exp` | 默认验证：返回仅含 `sub` 的字典；要求 `exp`：抛出 `jwt.MissingRequiredClaimError` |

第三张令牌的签名和内容不变。默认验证只检查已有的 `exp`；加上 `require` 后，缺字段本身就会被拒绝。已过期的令牌则带着 `exp`，只是该时刻已经过去。

在 Memory v1 目录运行：

```bash
uv run --frozen --no-sync python practice/04_jwt_expiration.py
```

## 资料

- [RFC 7519 §4：标准与自定义字段](https://www.rfc-editor.org/rfc/rfc7519.html#section-4)
- [PyJWT 2.15.1：过期时间](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#expiration-time-claim-exp)与[要求字段存在](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims)
