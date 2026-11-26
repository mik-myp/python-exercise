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
