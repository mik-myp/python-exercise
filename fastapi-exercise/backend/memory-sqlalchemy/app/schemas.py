# pydantic 模型

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    MISSING,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

ReadingStatus = Literal["want", "reading", "finished"]

EntrySort = Literal["created_at_desc", "created_at_asc"]

NoteSort = Literal["created_at_desc", "created_at_asc"]


class ForbidBaseModel(BaseModel):
    """禁止未声明额外字段的公共请求基类。"""

    model_config = ConfigDict(extra="forbid")


class NoQuery(ForbidBaseModel):
    """拒绝接口未声明的任何查询参数。"""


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


class TagCreate(ForbidBaseModel):
    """校验创建标签请求的标签名。"""

    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]


class TagPublic(BaseModel):
    """对外公开的标签信息，将 ORM 的 id 映射为 tag_id。"""

    model_config = ConfigDict(from_attributes=True)

    tag_id: str = Field(validation_alias="id")
    name: str
    created_at: datetime


class TagUpdate(ForbidBaseModel):
    """校验重命名标签请求的新标签名。"""

    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
    ]


class EntryCreate(ForbidBaseModel):
    """校验添加书架记录的请求体，包含严格整数评分与日期顺序校验。"""

    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    author: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    status: ReadingStatus = "want"

    rating: Annotated[int | None, Field(strict=True, ge=1, le=5, default=None)]

    started_at: date | None = None

    finished_at: date | None = None

    @model_validator(mode="after")
    def validate_date_order(self):
        """确保开始阅读日期不晚于完成阅读日期。"""
        if (
            self.started_at is not None
            and self.finished_at is not None
            and self.started_at > self.finished_at
        ):
            raise ValueError("开始日期不能晚于结束日期")
        return self


class BookPublic(BaseModel):
    """对外公开的书目信息，将 ORM 的 id 映射为 book_id。"""

    model_config = ConfigDict(from_attributes=True)

    book_id: str = Field(validation_alias="id")

    title: str

    author: str


class EntryPublic(BaseModel):
    """对外公开的单条书架记录（含嵌套书目与标签列表）。"""

    entry_id: str

    book: BookPublic

    status: ReadingStatus

    rating: int | None

    started_at: date | None

    finished_at: date | None

    tags: list[TagPublic]

    created_at: datetime

    updated_at: datetime


class EntryUpdate(ForbidBaseModel):
    """校验书架局部更新请求体，用 MISSING 区分未传与显式传 null。"""

    status: ReadingStatus | MISSING = MISSING

    rating: Annotated[int, Field(strict=True, ge=1, le=5)] | None | MISSING = MISSING

    started_at: date | None | MISSING = MISSING

    finished_at: date | None | MISSING = MISSING


class EntryListQuery(ForbidBaseModel):
    """校验书架列表的分页、筛选、搜索与排序查询参数。"""

    offset: Annotated[int, Field(ge=0)] = 0

    limit: Annotated[int, Field(ge=1, le=100)] = 20
    q: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
        ]
        | None
    ) = None
    status: ReadingStatus | None = None
    tag_id: str | None = None
    sort: EntrySort = "created_at_desc"


class EntryListPublic(BaseModel):
    """书架列表的分页响应结构。"""

    items: list[EntryPublic]
    total: int
    offset: int
    limit: int


class NoteCreate(ForbidBaseModel):
    """校验创建读书笔记请求的标题、正文与可选书架关联。"""

    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    entry_id: str | None = None


class NotePublic(BaseModel):
    """对外公开的读书笔记信息，将 ORM 的 id 映射为 note_id 并过滤 user_id。"""

    model_config = ConfigDict(from_attributes=True)

    note_id: str = Field(validation_alias="id")
    entry_id: str | None
    title: str
    content: str
    created_at: datetime
    updated_at: datetime


class NoteListPublic(BaseModel):
    """读书笔记列表的分页响应结构。"""

    items: list[NotePublic]
    total: int
    offset: int
    limit: int


class NoteListQuery(ForbidBaseModel):
    """校验读书笔记列表的分页、书架筛选、搜索与排序参数。"""

    offset: Annotated[int, Field(ge=0)] = 0

    limit: Annotated[int, Field(ge=1, le=100)] = 20
    q: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
        ]
        | None
    ) = None

    entry_id: str | None = None

    sort: NoteSort = "created_at_desc"


class NoteUpdate(ForbidBaseModel):
    title: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
        ]
        | MISSING
    ) = MISSING
    content: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | MISSING
    ) = MISSING
    entry_id: str | None | MISSING = MISSING
