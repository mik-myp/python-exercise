from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints


class BookBase(BaseModel):
    title: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1),
    ]
    author: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1),
    ]
    status: Annotated[Literal["want", "reading", "finished"], Field()] = "want"


class BookCreate(BookBase):
    model_config = {"extra": "forbid"}


class BookUpdate(BaseModel):
    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None
    ) = None

    author: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None
    ) = None

    status: Literal["want", "reading", "finished"] | None = None


class BookPublic(BookBase):
    id: Annotated[str, Field()]


class BookStore(BookPublic):
    owner_id: Annotated[str, Field()]
