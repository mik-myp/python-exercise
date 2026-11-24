# Memory 05：JWT 主体与当前用户

最近更新：2026-11-23

通过签名和有效期校验后（见 [第 3 篇](03-JWT签名与密钥.md)、[第 4 篇](04-JWT过期时间与必填字段.md)），服务端拿到了可信的 `sub`。但这还不代表认证完成——还必须拿着 `sub` 查一次当前用户存储，确认这个账号现在仍然存在。

---

## 1. 为什么 `jwt.decode()` 通过后还要查用户

完整的身份还原分为两层，职责不能混为一谈：

```text
收到令牌 -> PyJWT 验签/必填/时效 -> 取出可信 sub -> 查询当前用户存储 -> 得到用户或拒绝
```

| 层次 | 负责方 | 验证通过后能保证什么 |
|---|---|---|
| 令牌校验 | PyJWT（固定算法 + `require: ["sub", "exp"]`） | 令牌由本服务签发、未篡改、未过期，`sub` 可信 |
| 用户核对 | 应用层（用 `sub` 查用户存储） | 该用户当前仍然存在且有效，否则拒绝认证 |

- **PyJWT 看不到用户存储**：即使账号已被删除或内存服务已重启，只要密钥不变、没过期，`jwt.decode()` 依然成功。
- **应用不能跳过验签直接查库**：未验签的 `sub` 可以任意伪造，必须先验签再查存储。
- **认证不等于授权**：两层都通过只说明“你是谁”；你能否读改某条书架记录，仍需在业务查询中核对资源归属。

---

## 2. 按用户 ID 查找与重启失效场景

下面演示拿到验签后的 `sub` 查内存字典，以及账号消失后的结果变化：

```python
users = {"user-1": {"id": "user-1", "username": "reader"}}
verified_claims = {"sub": "user-1"}

user_id = verified_claims["sub"]
print(users.get(user_id))   # {'id': 'user-1', 'username': 'reader'}
print(users.get("user-2"))  # None
```

用 `dict.get()` 查找并判断 `is None`，可以干净区分“用户不存在”与有效记录。

在 Memory v1 内存版中，服务重启相当于执行 `users.clear()`：

| 阶段 | 令牌与密钥 | `jwt.decode()` | `users.get(sub)` | 最终认证结果 |
|---|---|---|---|---|
| 账号存在 | 同一张未过期令牌 + 同一密钥 | 成功，返回 `sub="user-1"` | 返回用户记录 | **通过** |
| 服务重启 / `users.clear()` 后 | 同一张未过期令牌 + 同一密钥 | **仍然成功** | 返回 `None` | **拒绝认证** |

> **关键边界**：内存版重启后旧令牌失效，根因可能有两个——如果密钥变了，失败在 `jwt.decode()`；如果密钥保持不变（见 [第 6 篇](06-从环境变量读取签名密钥.md)），失败在用户查找返回 `None`。

---

## 对应脚本与资料

- 练习脚本：[05_jwt_subject.py](../practice/05_jwt_subject.py)（在 `fastapi-exercise/backend/memory/` 运行 `uv run python practice/05_jwt_subject.py`）
- 参考：[RFC 7519 §4.1.2：`sub` Claim](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1.2) · [PyJWT 2.15.1：必填声明](https://pyjwt.readthedocs.io/en/2.15.1/usage.html#requiring-presence-of-claims) · [Python 3.13：`dict.get()`](https://docs.python.org/3.13/library/stdtypes.html#dict.get) · [Python 3.13：`dict.clear()`](https://docs.python.org/3.13/library/stdtypes.html#dict.clear)
