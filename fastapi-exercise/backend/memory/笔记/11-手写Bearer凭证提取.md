# Memory 11：手写 Bearer 凭证提取

最近更新：2026-11-23

通过 `Header()` 拿到的是整条 `Authorization` 字符串（如 `"Bearer Demo-Token"`），并不会自动拆开。在引入 FastAPI 内置的 `HTTPBearer` 之前，本篇先用普通字符串操作手写一次 Bearer 提取依赖，把每一条格式边界摸清楚。

---

## 1. 拆解请求头的三步字符串操作

对 `Authorization: Bearer Demo-Token`，提取只做三件互不越界的事：

| 步骤 | 操作 | 作用与边界 |
|---|---|---|
| 1. 拆分方案与剩余文本 | `authorization.partition(" ")` | 按首个空格分成 `(scheme, separator, remainder)`；即使没有空格也返回三段，不抛异常 |
| 2. 清理分隔空格 | `remainder.lstrip(" ")` | 去掉方案与令牌之间多余的普通空格；不碰令牌内部字符或制表符 |
| 3. 归一化方案名 | `scheme.lower()` | 仅把方案名转小写用于比较；**绝不对令牌内容转小写** |

最小演示：

```python
authorization = "bEaReR   Demo-Token"
scheme, separator, remainder = authorization.partition(" ")
token = remainder.lstrip(" ")

print(repr(scheme), repr(separator), repr(remainder), repr(token))
# 'bEaReR' ' ' '  Demo-Token' 'Demo-Token'
print(scheme.lower() == "bearer")
# True
```

> **常见手误**：`scheme.lower` 是方法对象，`scheme.lower()` 才是调用后的小写字符串。若漏写括号写成 `scheme.lower != "bearer"`，方法对象永远不等于字符串，会把所有合法请求一并拒绝。

---

## 2. 合法与拒绝的六种输入对照

校验必须先判断 `authorization is None`（`None` 没有 `partition()` 方法），再依次核对分隔符、方案名和非空令牌。任一条件不满足，统一按 [共同接口契约](../../API.md#2-认证与隔离) 抛 `401` + `WWW-Authenticate: Bearer`：

| `Authorization` 输入 | 处理结果 | 原因 |
|---|---|---|
| `Bearer Demo-Token` | 返回 `"Demo-Token"` | 方案正确，凭证非空 |
| `bearer Demo-Token` / `bEaReR Demo-Token` | 返回 `"Demo-Token"` | 认证方案不区分大小写，令牌保持原大小写 |
| `Bearer   Demo-Token` | 返回 `"Demo-Token"` | 多余分隔空格已用 `lstrip(" ")` 清理 |
| 缺少头或空字符串 `""` | 抛 `401` | 没有凭证 |
| `Basic Demo-Token` | 抛 `401` | 不是 Bearer 方案 |
| `Bearer`、`Bearer ` 或后面全是空格 | 抛 `401` | 缺少非空令牌字符串 |

---

## 3. 路由拿到的是什么？边界在哪里？

依赖最后写 `return token`（而不是 `return authorization`），路由参数收到的就是剥离了 `Bearer ` 前缀的纯令牌字符串。

但提取成功只意味着**请求头格式合法**，不代表 `token` 是合法 JWT，也不代表通过认证。后续仍需走完验签、过期与查用户（见 [第 7 篇](07-Bearer请求头.md) 的四段链路）。

下一篇把这套手写提取逻辑替换为 FastAPI 内置的 `HTTPBearer`：[第 12 篇](12-HTTPBearer与凭证对象.md)。

---

## 对应脚本与资料

- 练习脚本：[11_bearer_token.py](../practice/11_bearer_token.py)
  ```bash
  # 在 fastapi-exercise/backend/memory/ 目录运行
  uv run uvicorn 11_bearer_token:app --app-dir practice --host 127.0.0.1 --port 8001

  # 正常提取（返回 {"token_length":10}）
  curl -i -H 'Authorization: Bearer Demo-Token' http://127.0.0.1:8001/demo/token-info

  # 三类 401 拒绝
  curl -i http://127.0.0.1:8001/demo/token-info
  curl -i -H 'Authorization: Basic Demo-Token' http://127.0.0.1:8001/demo/token-info
  curl -i -H 'Authorization: Bearer' http://127.0.0.1:8001/demo/token-info
  ```
- 参考：[RFC 6750 §2.1：Bearer 请求头与空格](https://www.rfc-editor.org/rfc/rfc6750.html#section-2.1) · [RFC 9110 §11.1：认证方案大小写](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.1) · [Python 3.13：`str.partition()`](https://docs.python.org/3.13/library/stdtypes.html#str.partition) · [`str.lower()`](https://docs.python.org/3.13/library/stdtypes.html#str.lower) · [`str.lstrip()`](https://docs.python.org/3.13/library/stdtypes.html#str.lstrip)
