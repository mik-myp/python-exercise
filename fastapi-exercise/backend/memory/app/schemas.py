from typing import Annotated, Literal

from pydantic import MISSING, BaseModel, ConfigDict, Field, StringConstraints

ReadingStatus = Literal["want", "reading", "finished"]

UsernameStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]
PasswordStr = Annotated[str, Field(min_length=8, max_length=128)]
TitleStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]
AuthorStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class NoQuery(BaseModel):
    """拒绝未声明的查询参数。"""

    model_config = ConfigDict(extra="forbid")


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: UsernameStr
    password: PasswordStr


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: UsernameStr
    password: PasswordStr


class UserPublic(BaseModel):
    id: str
    username: str


class UserStored(BaseModel):
    """内存中的用户记录，仅在服务端内部流转。"""

    id: str
    username: str
    password_hash: str


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class EntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: TitleStr
    author: AuthorStr
    status: ReadingStatus = "want"


class EntryUpdate(BaseModel):
    """部分更新模型：字段可省略，但拒绝显式 null。"""

    model_config = ConfigDict(extra="forbid")
    title: TitleStr | MISSING = MISSING
    author: AuthorStr | MISSING = MISSING
    status: ReadingStatus | MISSING = MISSING


class EntryStored(BaseModel):
    """内存中的书架记录，包含所属用户 ID。"""

    entry_id: str
    user_id: str
    title: str
    author: str
    status: ReadingStatus


class BookPublic(BaseModel):
    title: str
    author: str


class EntryPublic(BaseModel):
    entry_id: str
    book: BookPublic
    status: ReadingStatus


def to_public_entry(entry: EntryStored) -> EntryPublic:
    return EntryPublic(
        entry_id=entry.entry_id,
        book=BookPublic(title=entry.title, author=entry.author),
        status=entry.status,
    )
