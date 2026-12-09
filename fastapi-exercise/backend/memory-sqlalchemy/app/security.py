from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import SECRET_KEY
from app.models import User

# 延迟校验签名密钥：放到 security.py 导入时才检查，避免纯 Alembic 迁移或只测连库时被卡住
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY 不存在")

JWT_ALGORITHM = "HS256"  # 对称签名算法：签发与验签共用服务端 SECRET_KEY

ACCESS_TOKEN_SECONDS = 1800  # 访问令牌有效期：30 分钟（1800 秒）

hasher = PasswordHash.recommended()  # 默认使用 Argon2id 单向加盐哈希（不可解密，只能重新算哈希比对）


# 防计时攻击的假哈希：
# - 账号不存在时如果直接 return 401（耗时 1ms），而账号存在但密码错要跑一次 Argon2（耗时 ~50ms），攻击者凭响应快慢就能枚举出哪些用户名已注册
# - 提前算好一份假哈希，账号不存在时也空跑一次校验，把两条失败路径的耗时拉平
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
