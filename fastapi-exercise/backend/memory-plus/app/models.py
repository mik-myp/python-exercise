"""Pydantic 模型：同一个业务对象在不同边界使用不同类型。

阅读顺序建议：
1. UserCreate / BookCreate：客户端能提交什么。
2. UserStored / BookStored：服务端内部完整保存什么。
3. UserPublic / BookPublic：接口允许返回什么。
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]
BookTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
BookAuthor = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
BookStatus = Literal["want", "reading", "finished"]


class UserBase(BaseModel):
    """用户公开字段；username 在进入模型时去掉两端空白。"""

    username: Username


class UserCreate(UserBase):
    """注册输入：只有用户名和明文密码，不允许客户端提交 id。"""

    model_config = ConfigDict(extra="forbid")

    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserPublic(UserBase):
    """用户输出：包含服务端生成的字符串 UUID，不包含密码材料。"""

    id: str


class UserStored(UserPublic):
    """内部用户记录：公开信息 + Argon2 密码哈希。"""

    hashed_password: str


class Token(BaseModel):
    """登录输出：JWT 字符串和令牌类型。"""

    access_token: str
    token_type: str = "bearer"


class BookBase(BaseModel):
    """书本公开业务字段。"""

    title: BookTitle
    author: BookAuthor
    status: BookStatus = "want"


class BookCreate(BookBase):
    """创建输入：额外字段拒绝，避免客户端提交 id / owner_id。"""

    model_config = ConfigDict(extra="forbid")


class BookUpdate(BaseModel):
    """PATCH 输入：字段可省略；显式 null 会在路由中返回 422。"""

    model_config = ConfigDict(extra="forbid")

    title: BookTitle | None = None
    author: BookAuthor | None = None
    status: BookStatus | None = None


class BookPublic(BookBase):
    """书本输出：包含 ID，不包含 owner_id。"""

    id: str


class BookStored(BookPublic):
    """内部书本记录：公开信息 + 归属用户 ID。"""

    owner_id: str
