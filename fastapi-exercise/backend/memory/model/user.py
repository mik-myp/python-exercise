from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class UserBase(BaseModel):
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]


class UserCreate(UserBase):
    password: Annotated[str, Field(min_length=8, max_length=128)]


class UserPublic(UserBase):
    id: Annotated[str, Field()]


class UserStored(UserPublic):
    hashed_password: Annotated[str, Field()]


class Token(BaseModel):
    access_token: Annotated[str, Field()]
    token_type: Annotated[str, Field()]
