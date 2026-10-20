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


class Comment(BaseModel):
    content: str
    author_email: EmailStr
    likes: int = 0


class BlogPost(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    content: Annotated[str, Field(min_length=10)]
    view_count: int = 0
    is_published: bool = False

    tags: list[str] = Field(default_factory=list)

    # created_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
    created_at: datetime = Field(default_factory=partial(datetime.now, tz=UTC))

    author: User

    status: Literal["draft", "published", "archived"] = "draft"
    slug: Annotated[str, Field(pattern=r"^[a-z0-9-]+$")]

    comments: list[Comment] = Field(default_factory=list)


post_data = {
    "title": "博客标题",
    "content": "博客内容博客内容博客内容",
    "slug": "understading-pydantic",
    "author": {
        "username": "mikmyp",
        "email": "mikmyp@gmail.com",
        "age": 20,
        "password": "123456",
    },
    "comments": [
        {"content": "1", "author_email": "mikmyp1@qq.com", "likes": 20},
        {"content": "2", "author_email": "mikmyp2@qq.com", "likes": 50},
    ],
}

try:
    post = BlogPost.model_validate(post_data)

    print("博客信息：", post.model_dump_json(indent=2))
except ValidationError as e:
    print(e)
