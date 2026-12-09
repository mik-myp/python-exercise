# Memory v2 · 09：当前用户依赖链、Bearer 认证与模块职责边界

最近更新：2026-11-30

注册和登录都能跑通后，这一步完成认证闭环的最后一环 **`GET /api/v2/users/me`**；同时针对多处重复的 `401` 异常封装 `unauthorized_error`，并整理好当前 6 个文件的职责边界。

---

## 1. JWT 验签与 `sub` 校验（[app/security.py](../app/security.py)）

JWT 前两段任何人都能 Base64 解码，服务端只认 `jwt.decode(...)` 用 `SECRET_KEY` 验签通过且未过期的令牌，并强制要求 `sub` 为非空字符串：

```python
def decode_access_token(token: str) -> str:
    """验签并校验过期时间，成功时返回令牌里的用户 ID。"""
    # 1. 必须用服务端密钥验签（JWT 载荷只是 Base64 编码，任何人都能解开看，只有验签通过才可信）
    #    - algorithms=[JWT_ALGORITHM]：写死白名单算法，防止客户端把头改成 alg="none" 绕过验签
    #    - require=["sub", "exp"]：强制要求令牌必须包含用户 ID 和过期时间，缺任一项都直接拒收
    token_claims = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={
            "require": ["sub", "exp"],
        },
    )

    # 2. 防御校验：确保 sub 是非空字符串，避免异常载荷混入后续查库
    sub = token_claims["sub"]

    if not isinstance(sub, str) or not sub:
        raise jwt.InvalidTokenError("invalid sub claim")

    return sub
```

---

## 2. `get_current_user` 依赖链：从初版踩坑到封装 `unauthorized_error`

收到受保护请求时，依赖链按顺序过 4 关，任一关失败都统一抛出 `401` + `WWW-Authenticate: Bearer`：

```text
Authorization 请求头
  ──► ① HTTPBearer(auto_error=False) 提取 Bearer 凭证（无头/格式错 → 401）
  ──► ② decode_access_token 验签并校验 exp/sub（篡改/过期 → 401）
  ──► ③ db.get(User, user_id) 按主键查库确认用户存在（查不到 → 401）
  ──► ④ 返回 User ORM 实例注入路由
```

### ① 初版亲眼踩到的两个 500 坑

```python
# ❌ 初版：漏判 credentials 为 None，也漏捕获 jwt.InvalidTokenError
BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(BEARER_SCHEME)],
    db: Annotated[Session, Depends(get_db)],
):
    user_id = decode_access_token(credentials.credentials)

    current_user = db.scalar(select(User).where(User.id == user_id))

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证凭证无效",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return current_user
```

- **坑 1**：设了 `HTTPBearer(auto_error=False)` 后，缺少 `Authorization` 头时 FastAPI 不会代抛异常，而是传入 `credentials = None`——不判空直接取 `.credentials` 会直接炸 `500 AttributeError`。
- **坑 2**：篡改或过期 token 时 `PyJWT` 会抛出 `jwt.InvalidTokenError`——不捕获同样会直接炸 `500`。

### ② 演进：封装 `unauthorized_error` 与整理认证辅助函数

修完上面两个 500 坑后，发现同样的 `HTTPException(401, ..., headers={"WWW-Authenticate": "Bearer"})` 在 `get_current_user` 里要写 3 次、在登录里也要写 1 次。

这时就可以把 `unauthorized_error`、`find_user_by_username` 和 `authenticate_user` 集中放进 [app/security.py](../app/security.py)，让 [app/deps.py](../app/deps.py) 只保留纯粹的 FastAPI `Depends` 依赖（`get_db`、`get_current_user`），同时用 `db.get(User, user_id)` 替代 `select(...).where(User.id == ...)` 按主键查单条记录。

### ③ 重构 `authenticate_user` 时踩到的“双次哈希反向计时差”坑

把 `authenticate_user` 改写成直接调用 `unauthorized_error` 时，顺手合并了判断条件，却意外埋了一个反向计时差坑：

```python
# ❌ 踩坑写法：用户不存在跑 1 次哈希（~30ms），密码错却跑了 2 次（~60ms）！
def authenticate_user(db: Session, username: str, password: str) -> User:
    db_user = find_user_by_username(db, username)

    if db_user and verify_password(password, db_user.password_hash):
        return db_user

    verify_dummy_password(password)  # 密码错时又额外多跑了一遍！
    unauthorized_error()
```

```python
# ✅ 修正后：拆成独立分支，两条失败路径严格各跑 1 次哈希
def authenticate_user(db: Session, username: str, password: str) -> User:
    """校验登录用户名与密码，失败时统一抛出 401。"""
    # 1. 先按用户名查库
    db_user = find_user_by_username(db, username)

    # 2. 用户不存在时跑一次假哈希，再返回统一 401
    if not db_user:
        verify_dummy_password(password)
        unauthorized_error("用户名或密码错误")

    # 3. 用户存在时校验密码哈希，确保失败路径严格只跑一次哈希
    if verify_password(password, db_user.password_hash):
        return db_user

    unauthorized_error("用户名或密码错误")
```

### ④ 最终整理好的 [app/security.py](../app/security.py)（新增认证段）与 [app/deps.py](../app/deps.py)

[app/security.py](../app/security.py) 末尾新增的 3 个认证函数：

```python
def unauthorized_error(detail: str = "认证凭证无效"):
    """抛出带 Bearer 挑战头的统一 401 异常。"""
    # HTTP 规范要求 401 响应必须携带 WWW-Authenticate 头，告知客户端这里需要 Bearer 认证
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def find_user_by_username(db: Session, username: str) -> User | None:
    """按精确用户名查找用户，不存在时返回 None。"""
    return db.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()


def authenticate_user(db: Session, username: str, password: str) -> User:
    """校验登录用户名与密码，失败时统一抛出 401。"""
    # 1. 先按精确用户名查库（users.username 使用 C 排序规则，区分大小写）
    db_user = find_user_by_username(db, username)

    # 2. 账号不存在：先跑一次假哈希拉平耗时，再返回与“密码错误”完全相同的 401 提示，防止枚举用户名
    if not db_user:
        verify_dummy_password(password)
        unauthorized_error("用户名或密码错误")

    # 3. 账号存在：用单向哈希比对密码，且确保无论失败原因如何，都严格只跑 1 次哈希并统一报“用户名或密码错误”
    if verify_password(password, db_user.password_hash):
        return db_user

    unauthorized_error("用户名或密码错误")
```

[app/deps.py](../app/deps.py) 保持极简，只留两个 `Depends` 依赖：

```python
from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import User
from app.security import decode_access_token, unauthorized_error

# 提取请求头 Authorization: Bearer <token>：
# - 必须设 auto_error=False，因为默认 True 在缺请求头时会直接返回 403 且不带 WWW-Authenticate 头
# - 关掉后由我们自己在下方统一抛出标准的 401 + WWW-Authenticate: Bearer
BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """为每个 HTTP 请求提供独立数据库 Session，请求结束后自动关闭归池。"""
    with SessionLocal() as db:
        yield db


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER_SCHEME)],
    db: Annotated[Session, Depends(get_db)],
):
    """解析 Bearer 令牌并查库，返回当前登录用户。"""
    # 1. 缺少 Authorization 请求头或前缀不是 Bearer，直接统一返 401
    if not credentials:
        unauthorized_error()

    # 2. 用服务端密钥验签并检查过期时间 exp，取出载荷里的用户 ID（sub）
    #    只要令牌伪造、被篡改、签名不对或已过期，PyJWT 都会抛 InvalidTokenError，统一转 401
    try:
        user_id = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        unauthorized_error()

    # 3. 令牌验签通过不代表账号一定还在（例如用户已被注销删除），按主键回查一次数据库兜底
    current_user = db.get(User, user_id)

    if not current_user:
        unauthorized_error()

    return current_user
```

> `get_current_user` 内部依赖同步 `get_db` 并查库，遵循第 06 篇的红线，必须使用普通 `def`。

---

## 3. 精简后的 `login` 与新增 `GET /api/v2/users/me`（[app/main.py](../app/main.py)）

`authenticate_user` 迁入 `app/security.py` 并直接处理 `401` 后，`login` 路由清爽很多，紧接着挂载 `GET /api/v2/users/me`：

> **演进提示**：下面保留的是路由还集中在 `app/main.py` 时的形态；第 23 篇会将认证路由整体拆分到 [app/routers/auth.py](../app/routers/auth.py)。

```python
@app.post(
    "/api/v2/auth/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
)
def login(
    query: Annotated[NoQuery, Query()],
    data: Annotated[LoginInput, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """校验用户名与密码，通过后签发短期 Bearer JWT。"""
    # 1. 验证凭据，失败时内部统一抛出 401
    existing_user = authenticate_user(db, data.username, data.password)

    # 2. 用用户 ID 签发访问令牌并按契约结构返回
    token = create_access_token(existing_user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_SECONDS,
    }


@app.get(
    "/api/v2/users/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
def get_current_user_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    query: Annotated[NoQuery, Query()],
):
    """返回当前登录用户的公开资料。"""
    # 认证和查库已由 get_current_user 依赖完成，这里直接交由响应模型过滤输出
    return current_user
```

FastAPI 通过 `UserPublic`（已配 `from_attributes=True`）自动序列化 `current_user`，只公开 `id` 与 `username`。

---

## 4. 方法与变量怎么分文件？单向依赖金字塔

写完认证闭环后，项目已有 6 个核心模块。记住这张**只允许上层 `import` 下层、绝不反向引用**的单向依赖图：

```text
第 5 层（顶层装配与路由）
  app/main.py      ← FastAPI 实例、全局 422 脱敏、全部路由（接口多了再拆 routers/）
        │
第 4 层（FastAPI 请求级 Depends 依赖）
  app/deps.py      ← BEARER_SCHEME、get_db、get_current_user
        │
第 3 层（安全与认证工具）
  app/security.py  ← 密码哈希/校验、JWT 签发/验签、unauthorized_error、用户登录认证
        │
第 2 层（数据形状定义，互不依赖）
  app/models.py    ← SQLAlchemy 数据库表结构（只依赖 db.Base）
  app/schemas.py   ← Pydantic 请求/响应/查询参数模型（不依赖数据库）
        │
第 1 层（底层数据库连接）
  app/db.py        ← engine、SessionLocal、NAMING_CONVENTION、Base
```

### 放文件前的 3 句自检口诀

1. **它是路由通用的 `Depends` 依赖吗？**：是就放 `deps.py`（如 `get_db`、`get_current_user`）。
2. **它描述“数据库表”还是“接口 JSON”？**：数据库表放 `models.py`，接口请求/响应/查询参数放 `schemas.py`。
3. **依赖箭头有没有逆行？**：只要下层（如 `security.py` 或 `models.py`）试图 `import` 上层（如 `deps.py` 或 `main.py`），就说明位置放反了。

---

## 5. 30 秒速查 Q&A

### Q1：为什么 `HTTPBearer` 必须设 `auto_error=False`？

默认的 `auto_error=True` 在缺少 `Authorization` 请求头时会返回 `403` 且不带 `WWW-Authenticate` 头；关掉后才能在 `get_current_user` 里统一抛出符合 HTTP 规范的 `401 + WWW-Authenticate: Bearer`。

### Q2：JWT 已经验签通过且未过期，为什么 `get_current_user` 还要按主键 `db.get(User, user_id)` 查一次库？

JWT 是无状态的，签发后即便该账号已被删除或禁用，旧令牌在过期前依然能通过验签；回查一次主键既能兜底确认账号仍存在，也顺手把完整 `User` 对象注入给路由使用。

### Q3：`jwt.decode(...)` 为什么一定要传 `algorithms=[JWT_ALGORITHM]` 和 `options={"require": ["sub", "exp"]}`？

写死算法白名单可防客户端把 JWT 头改成 `alg="none"` 绕过验签；强制 `require` 可防漏带过期时间 `exp` 的永不过期令牌混入系统。

### Q4：合并 `if db_user and verify_password(...)` 并在后面补 `verify_dummy_password(...)` 为什么会翻车？

账号存在但密码错误时，会先跑一遍真哈希再跑一遍假哈希（耗时翻倍 ~60ms），而账号不存在只跑 1 次假哈希（~30ms），反而制造出反向计时差暴露账号是否存在。
