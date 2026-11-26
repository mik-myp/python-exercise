# Memory v2 · 08：登录接口与 JWT 签发

最近更新：2026-11-26

注册接口跑通后，这一步实现 **`POST /api/v2/auth/login`**：按用户名查库、校验密码与假哈希、签发短期 Bearer JWT。

---

## 1. 模型演进：抽 `ForbidBaseModel` 并新增登录模型

在 [app/schemas.py](../app/schemas.py) 里，`NoQuery`、`UserCreate` 和新增的 `LoginInput` 都需要 `ConfigDict(extra="forbid")`。顺手抽一个极简基类 `ForbidBaseModel` 复用，并补上 `AccessToken`：

```python
# pydantic 模型

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ForbidBaseModel(BaseModel):
    """禁止未声明额外字段的公共请求基类。"""

    model_config = ConfigDict(extra="forbid")


class NoQuery(ForbidBaseModel):
    """拒绝接口未声明的任何查询参数。"""

    pass


class UserCreate(ForbidBaseModel):
    """校验注册请求的用户名和密码。"""

    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserPublic(BaseModel):
    """对外公开的用户信息，过滤掉密码哈希等内部字段。"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str


class LoginInput(ForbidBaseModel):
    """校验登录请求的用户名和密码。"""

    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]


class AccessToken(BaseModel):
    """登录成功后返回的 Bearer 访问令牌结构。"""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
```

> `token_type: Literal["bearer"] = "bearer"` 比泛泛的 `str` 更严：既锁死了契约要求的小写 `"bearer"`，也让 `/docs` 自动展示精确枚举值。

---

## 2. 补齐密钥校验、密码验证与 JWT 签发（[app/security.py](../app/security.py)）

在本地 `.env` 与 [.env.example](../.env.example) 补上 v2 独立的 `SECRET_KEY`（至少 32 字节，不与 v1 共用），随后在 `app/security.py` 中补充启动判空与登录所需工具：

```python
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

# 读取项目根目录的 .env，并强制校验 JWT 签名密钥已配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY 不存在")

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_SECONDS = 1800

hasher = PasswordHash.recommended()  # 默认使用 Argon2id 单向加盐哈希


# 用户不存在时用这份假哈希空跑一次校验，缩小和真实密码校验的耗时差
DUMMY_PASSWORD_HASH = hasher.hash("dummy_password")


def hash_password(password: str) -> str:
    """将明文密码转为带随机盐的哈希字符串。"""
    return hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """校验明文密码是否与已存哈希匹配。"""
    return hasher.verify(password, password_hash)


def verify_dummy_password(password: str) -> bool:
    """对不存在的用户执行一次假哈希校验，避免响应过快暴露账号状态。"""
    return hasher.verify(password, DUMMY_PASSWORD_HASH)


def create_access_token(user_id: str) -> str:
    """为指定用户 ID 签发带过期时间的 HS256 JWT。"""
    # 1. 计算令牌过期时间（UTC）
    expires_at = datetime.now(UTC) + timedelta(seconds=ACCESS_TOKEN_SECONDS)

    # 2. 写入主体 sub 与过期时间 exp，并用服务端密钥签名
    claims = {"sub": user_id, "exp": expires_at}

    return jwt.encode(claims, SECRET_KEY, algorithm=JWT_ALGORITHM)
```

### 两条安全底线

- **密码哈希校验 ≠ 解密**：`verify_password` 是从哈希串里取出算法参数和随机盐，把用户刚输入的明文重新哈希一遍做常量时间比对；缺失 `SECRET_KEY` 必须启动即 `raise RuntimeError`，绝不静默生成随机密钥。
- **JWT Base64 解码 ≠ 加密**：JWT 的 `Header` 和 `Payload` 只是 Base64URL 编码，任何人都能解出来看，所以 `claims` 里只放不可变的 `sub`（`user.id`）和 `exp`（过期时间），绝不放敏感数据。

---

## 3. 查库辅助函数与登录路由（[app/main.py](../app/main.py)）

这一步先把 `find_user_by_username`、`authenticate_user` 和 `login` 直接写在 [app/main.py](../app/main.py) 里跑通：

```python
def find_user_by_username(db: Session, username: str) -> User | None:
    """按精确用户名查找用户，不存在时返回 None。"""
    return db.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    """校验登录用户名与密码，成功返回用户对象，失败返回 None。"""
    # 1. 先按用户名查库
    db_user = find_user_by_username(db, username)

    # 2. 用户不存在时跑一次假哈希，避免响应过快暴露账号状态
    if not db_user:
        verify_dummy_password(password)
        return None

    # 3. 用户存在时校验密码哈希
    if verify_password(password, db_user.password_hash):
        return db_user

    return None
```

### ① 踩坑记录：从 v1 切到 v2 漏传 `db` 导致 `TypeError`

v1 的存储是全局内存字典，辅助函数不需要传存储对象；切到 v2 后 `Session` 是**每个请求独享的**，所有查库函数必须把 `db: Session` 显式一层层传进去：

```python
# ❌ 初版漏传 db：直接报 TypeError: missing 1 required positional argument
existing_user = find_user_by_username(data.username)
existing_user = authenticate_user(data.username, data.password)

# ✅ 显式传入当前请求的 db
existing_user = find_user_by_username(db, data.username)
existing_user = authenticate_user(db, data.username, data.password)
```

### ② 顺手升级 `register`：先查重快速返回 + `IntegrityError` 并发兜底

有了 `find_user_by_username` 后，`register` 路由可以在哈希密码前先查一次库——普通重复注册直接返回 `409`（省去白跑一次昂贵的 Argon2 哈希），同时底下保留 `IntegrityError` `23505` 防并发竞争：

```python
@app.post(
    "/api/v2/auth/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    query: Annotated[NoQuery, Query()],
    data: Annotated[UserCreate, Body()],
    db: Annotated[Session, Depends(get_db)],
):
    """注册新用户；公开响应由 UserPublic 自动过滤密码哈希。"""
    # 1. 先查一次用户名，普通重复直接返回 409，省去白跑 Argon2 哈希
    existing_user = find_user_by_username(db, data.username)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在",
        )

    # 2. 对明文密码做单向加盐哈希，再构造用户对象
    password_hash = hash_password(data.password)

    user = User(username=data.username, password_hash=password_hash)

    # 3. 写入数据库；并发撞上唯一约束（23505）时先回滚再转 409
    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="用户名已存在",
            )
        else:
            raise

    # 4. 返回 ORM 实例，交由 UserPublic 按属性序列化
    return user
```

### ③ 登录路由（初版直接手写 `HTTPException` 401）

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
    # 1. 验证凭据；失败时统一返回 401 + Bearer 挑战头
    existing_user = authenticate_user(db, data.username, data.password)

    if not existing_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. 用用户 ID 签发访问令牌并按契约结构返回
    token = create_access_token(existing_user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_SECONDS,
    }
```

> **为什么账号不存在也要跑一次 `verify_dummy_password`？**
> Argon2id 故意设计得较慢（单次约 30ms）。如果不存在的账号直接秒回 `401`，攻击者就能靠响应耗时枚举用户名；跑一次同算法假哈希，再统一返回完全一致的 `401` 文案和 `WWW-Authenticate: Bearer` 响应头，即可把耗时拉齐（实测密码错误 ~29ms、用户不存在 ~33ms）。

---

## 4. 验证清单

1. **正确登录**：`POST /api/v2/auth/login` → `200`，返回 `access_token`、`token_type: "bearer"`、`expires_in: 1800`，解码后 `sub` 等于用户 `id`。
2. **密码错误 / 用户不存在**：均返回 `401` 与响应头 `WWW-Authenticate: Bearer`，且耗时接近。
3. **大小写敏感**：已注册小写用户名，用大写用户名登录 → `401`（验证数据库列级 `collation="C"` 生效）。
4. **非法输入与多余参数**：短密码或带 `?foo=1` → 脱敏 `422`。
