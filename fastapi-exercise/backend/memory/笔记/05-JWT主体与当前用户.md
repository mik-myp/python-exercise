# Memory 内存版 05：JWT 主体与当前用户

最近更新：2026-11-17

承接 [JWT 签名与密钥](03-JWT签名与密钥.md)和[过期时间与必填字段](04-JWT过期时间与必填字段.md)。这次只学一件事：令牌通过验证之后，怎样判断它对应的用户现在是否还存在？

## `jwt.decode()` 成功后，为什么还要查用户？

登录时，服务端用用户名找到账号、验证密码，再把这个账号的 ID 写进 JWT 的 `sub`。后续请求带上令牌，服务端可以从验证后的 `sub` 取得用户 ID，无须让用户再提交密码。

用 `options={"require": ["sub", "exp"]}` 验证令牌时，PyJWT 检查这两个字段是否提供，并按默认规则验证签名和过期时间。验证成功后，`jwt.decode()` 返回令牌内容字典。Memory 再用其中的 `sub` 去查当前的用户存储：找到记录就得到当前用户；找不到则[认证失败](../../API.md#2-认证与隔离)。PyJWT 只检查令牌，查找账号由 Memory 负责。

```text
收到令牌 → 验证签名、必填字段与时间 → 从 sub 取用户 ID → 查当前存储 → 得到用户或拒绝认证
```

`sub` 是字符串，不是整个用户记录。PyJWT 默认还会检查已提供的 `sub` 是否为字符串；这不能替代查询，也不能证明该 ID 存在。用户能否访问某一本书，则是取得当前用户后的权限判断。

## 用用户 ID 查内存字典

下面的独立示例只需要 Python。`verified_claims` 是手写数据，用来模拟已经验证过的令牌内容。`users` 用用户 ID 当字典的键，记录里只放本例需要的 `id` 和 `username`。

```python
users = {"user-1": {"id": "user-1", "username": "reader"}}
verified_claims = {"sub": "user-1"}

user_id = verified_claims["sub"]
print(users.get(user_id))
print(users.get("user-2"))
```

第一行输出是 `{'id': 'user-1', 'username': 'reader'}`，因为字典里有 `user-1`；第二行输出 `None`，因为 `dict.get()` 找不到键时默认返回 `None`。应用用 `is None` 判断用户不存在。

## 动手：同一张令牌，用户消失后还能用吗？（L2）

练习见 [05_jwt_subject.py](../practice/05_jwt_subject.py)。沿用上一练习的临时密钥、`HS256` 和 30 分钟有效期，把 `"user-1"` 写进 `sub`，只签发一张令牌。准备上面的 `users` 字典，验证时要求 `sub` 和 `exp` 都存在。每次先调用 `jwt.decode()`，再从返回值取 `sub` 查 `users`。

1. **账号还在。** 验证令牌成功，查到并打印 `user-1` 的记录。
2. **账号消失。** 调用 `users.clear()` 清空字典，模拟 v1 重启后内存里的用户都消失。保留同一张令牌和同一把密钥，重新验证并查找。解码仍成功，查找得到 `None`，打印“拒绝认证：用户不存在”。

在 Memory v1 目录运行 `uv run --frozen --no-sync python practice/05_jwt_subject.py`。这次只观察令牌验证和用户查找，无须启动 FastAPI。复习时对照两次结果：改变的是用户存储；同一张令牌仍通过相同验证，但已找不到当前用户。

## 资料

- [RFC 7519 §4.1.2：`sub` 的语义](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1.2)
- [PyJWT 2.15.1：要求字段存在](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims)
- [Python 3.13：`dict.get()`](https://docs.python.org/3.13/library/stdtypes.html#dict.get)与 [`dict.clear()`](https://docs.python.org/3.13/library/stdtypes.html#dict.clear)
