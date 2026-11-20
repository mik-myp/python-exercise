# Memory 内存版 05：JWT 主体与当前用户

最近更新：2026-11-19

承接 [JWT 签名与密钥](03-JWT签名与密钥.md)和[过期时间与必填字段](04-JWT过期时间与必填字段.md)。本篇把令牌验证结果接到应用的用户存储：验证通过后取出 `sub`，再决定这个身份现在是否仍有对应用户。

## `jwt.decode()` 成功后，为什么还要查用户？

登录时，服务端先按用户名查到账号并验证密码，再把账号 ID 写进 JWT 的 `sub`。后续请求携带令牌，服务端不要求客户端重复提交密码，而是验证令牌后使用可信的 `sub` 找回当前账号。

这里有两层不同的判断，不能合并成一次“JWT 验证”：

```text
收到令牌 → 验证签名、必填字段与时间 → 从 sub 取用户 ID → 查当前存储 → 得到用户或拒绝认证
```

| 层次 | 负责者 | 成功时能得到什么 |
|---|---|---|
| 验证令牌 | PyJWT：固定算法，要求 `sub`、`exp`，验证签名、时效和主体类型 | 已验证声明字典，其中的 `sub` 是字符串 ID |
| 查当前用户 | Memory：用该 ID 查询当前存储 | 现在仍存在的用户记录，否则按契约拒绝 |

PyJWT 不知道 Memory 的用户字典，因此不能替应用证明账号仍存在；应用也不能先信任未经验证的 ID 再查用户。验证、取 `sub`、查存储的顺序，分别保护声明可信度与身份当前有效性。即使两层都通过，资源归属仍要在后续查询中检查，认证不会自动授权所有书架数据。

## 用用户 ID 查内存字典

下面的独立示例只需要 Python。`verified_claims` 是手写数据，用来模拟已经验证过的令牌内容。`users` 用用户 ID 当字典的键，记录里只放本例需要的 `id` 和 `username`。

```python
users = {"user-1": {"id": "user-1", "username": "reader"}}
verified_claims = {"sub": "user-1"}

user_id = verified_claims["sub"]
print(users.get(user_id))
print(users.get("user-2"))
```

第一行得到用户字典，因为 `users` 中存在键 `user-1`；第二行得到 `None`，因为 `dict.get()` 找不到 `user-2`。`is None` 把“查不到”与其他可能的字典值分开。本例手写 `verified_claims`，因此只展示字典查找，不验证令牌，也不能把它当成认证实现。

## 动手：同一张令牌，用户消失后还能用吗？（L2）

练习见 [05_jwt_subject.py](../practice/05_jwt_subject.py)。用上一题的临时密钥、`HS256` 与 30 分钟有效期，只签发一张 `sub="user-1"` 的令牌。两轮验证都要求 `sub` 和 `exp`；每轮先调用 `jwt.decode()`，再将返回字典里的 `sub` 用作 `users` 的键。

1. **账号还在。** JWT 验证返回 `sub`，字典查找返回用户记录。
2. **账号消失。** 调用 `users.clear()` 模拟内存版重启。令牌和密钥都不变，JWT 验证仍成功，但字典查找改为 `None`，应输出“拒绝认证：用户不存在”。

在 Memory v1 目录运行 `uv run --frozen --no-sync python practice/05_jwt_subject.py`。这次只观察令牌验证和用户查找，无须启动 FastAPI。复习时对照两次结果：改变的是用户存储；同一张令牌仍通过相同验证，但已找不到当前用户。

## 资料

- [RFC 7519 §4.1.2：`sub` 的语义](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1.2)
- [PyJWT 2.15.1：要求字段存在](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims)
- [Python 3.13：`dict.get()`](https://docs.python.org/3.13/library/stdtypes.html#dict.get)与 [`dict.clear()`](https://docs.python.org/3.13/library/stdtypes.html#dict.clear)
