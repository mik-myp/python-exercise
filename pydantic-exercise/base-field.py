from datetime import UTC, datetime
from functools import partial
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    HttpUrl,
    SecretStr,
    ValidationError,
    ValidationInfo,
    computed_field,
    field_validator,
    model_validator,
)


class User(BaseModel):
    uid: UUID = Field(default_factory=uuid4)
    username: Annotated[str, Field(min_length=3, max_length=10)]
    email: EmailStr

    password: SecretStr
    website: HttpUrl | None = None

    age: Annotated[int, Field(ge=13, le=130)]
    verified_at: datetime | None = None

    bio: str = ""
    is_active: bool = True

    first_name: str = ""
    last_name: str = ""
    follower_count: int = 0

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not value.replace("_", "").isalnum():
            raise ValueError("用户名必须是字母数字（允许使用下划线）")
        return value.lower()

    @field_validator("website", mode="before")
    @classmethod
    def add_https(cls, value: str | None) -> str | None:
        if value and not value.startswith(("http://", "https://")):
            return f"https://{value}"
        return value

    @computed_field
    @property
    def display_name(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name} - {self.last_name}"
        return self.username

    @computed_field
    @property
    def is_influencer(self) -> bool:
        return self.follower_count >= 10000


try:
    user = User(
        username="123qq",
        email="mikmyp@gmail.com",
        age=18,
        password="123456",
        website="baidu.com",
        first_name="mik",
        last_name="myp",
        follower_count=99999,
    )
    print("用户信息：", user.model_dump_json(indent=2))
except ValidationError as e:
    print(e)

# print("用户密码：", user.password.get_secret_value())


class UserRegistration(BaseModel):
    email: EmailStr
    password: str
    comfirm_password: str

    @model_validator(mode="after")
    def passwords_match(self) -> "UserRegistration":
        if self.password != self.comfirm_password:
            raise ValueError("密码不一致")
        return self


# try:
#     registration = UserRegistration(
#         email="mikmyp@gmail.com", password="123456", comfirm_password="456789"
#     )
# except ValidationError as e:
#     print(e)


# class BlogPost(BaseModel):
#     title: Annotated[str, Field(min_length=1, max_length=200)]
#     content: Annotated[str, Field(min_length=10)]
#     view_count: int = 0
#     is_published: bool = False

#     tags: list[str] = Field(default_factory=list)

#     # created_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
#     created_at: datetime = Field(default_factory=partial(datetime.now, tz=UTC))

#     author_id: str | int

#     status: Literal["draft", "published", "archived"] = "draft"

#     slug: Annotated[str, Field(pattern=r"^[a-z0-9-]+$")]


# post = BlogPost(title="博客标题", content="博客内容博客内容博客内容", author_id=123)

# print("博客信息：", post)
