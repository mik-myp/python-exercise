# Memory 内存版 04：JWT 过期时间与必填字段

最近更新：2026-11-20

承接 [JWT 签名与密钥](03-JWT签名与密钥.md)：签名匹配说明令牌内容通过了签名验证，但一张内容完好的令牌也会到期。本篇用独立 Python 脚本观察 `exp` 的时间检查与必填检查，暂不接入路由或用户存储。

## `exp` 和 `expires_in` 表示什么？

登录响应要说明还能用多久，令牌验证则要知道截止到什么时候。二者来自同一有效期，但表达不同：

| 字段 | 所在位置 | 表达的量 |
|---|---|---|
| `expires_in` | 登录响应 JSON | 有效时长，本项目为 1800 秒 |
| `exp` | 已签名的 JWT 声明 | 到期时刻，以 Unix 时间戳表达 |

假设在 10:00 UTC 签发、有效期 30 分钟，时间关系如下。这是时间语义示意，不是一次实际签发日志：

```text
签发时刻 10:00
    ├─ expires_in = 1800：告诉客户端“有效时长是 1800 秒”
    └─ exp = 10:30：写入 JWT，供验证方比较当前时间
```

`expires_in` 只是接口返回给客户端的时长说明；`jwt.decode()` 不会读取它，也不会据此计算过期时间。服务端真正验证的是令牌内受签名保护的 `exp`。若签发时分别手写这两个值，客户端看到的有效时长可能与服务端实际截止时间不一致，因此应由同一时长配置生成两者。

## 默认检查和必填检查分别解决什么

PyJWT 默认验证已提供的 `exp` 是否到期，却不只因缺少它就拒绝。要求每张令牌都包含到期时刻，需要另外设置 `options={"require": ["exp"]}`：

| 检查 | 回答的问题 | 不能替代什么 |
|---|---|---|
| `require` 包含 `exp` | 字段有没有提供？ | 不替代时间有效性检查 |
| 默认过期验证 | 已提供的时刻是否仍有效？ | 不把字段自动变为必填 |

所以缺字段、字段已过期、字段未过期是三种不同输入。下面使用同一把密钥，只改变 exp 的存在性与时间值，分别观察两项检查；到达截止时刻后，过期检查会拒绝令牌。

### 字段名来自哪里

JWT 标准为常见声明定义了名称：`sub` 表示主体，本项目把字符串用户 ID 放在这里；`exp` 表示到期时间。标准不要求所有 JWT 都包含这两个声明，但[Memory 的认证方案](../../API.md#2-认证与隔离)要求它们，因此验证时同时写入 `options={"require": ["sub", "exp"]}`。

自定义字段如 `user_id`、`expires_at` 可以出现在内容中，但 PyJWT 不会把它们自动解释为标准声明。只提供 `expires_at` 不会触发 `exp` 的内置过期检查。验证后的 `sub` 怎样映射到当前用户，见[下一篇](05-JWT主体与当前用户.md)。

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

第三张令牌的签名和内容不变。默认验证只检查已有的 `exp`；加上 `require` 后，缺字段本身就会被拒绝。已过期的令牌则带着 `exp`，只是该时刻已经过去。对照时只改变 `exp` 是否存在或它的时间值，才能把“必填检查”和“到期检查”分开观察。

在 Memory v1 目录运行：

```bash
uv run --frozen --no-sync python practice/04_jwt_expiration.py
```

## 资料

- [RFC 7519 §4：标准与自定义字段](https://www.rfc-editor.org/rfc/rfc7519.html#section-4)
- [PyJWT 2.15.1：过期时间](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#expiration-time-claim-exp)与[要求字段存在](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims)
