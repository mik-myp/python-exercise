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

RetrievalMode = Literal["vector", "hybrid", "hybrid_rerank"]


class ForbidBaseModel(BaseModel):
    """禁止未声明额外字段的公共请求基类。"""

    # extra="forbid"：前端如果多传了未定义的字段（如拼错字段名或企图塞 user_id），直接 422 拒收而不是静默丢弃
    model_config = ConfigDict(extra="forbid")


class NoQuery(ForbidBaseModel):
    """拒绝接口未声明的任何查询参数（继承 extra="forbid"，只要 URL 带 ?foo=1 就直接 422）。"""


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

    # from_attributes=True：允许 Pydantic 直接读取 ORM 对象的属性（tag.id / tag.name），而不必先手动转 dict
    model_config = ConfigDict(from_attributes=True)

    # validation_alias="id"：输入读取 ORM 的 tag.id，输出序列化给前端时字段名叫 tag_id（同时天然过滤掉未声明的 user_id）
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

    # strict=True：只接受真正的 JSON 整数（如 5），拒绝 "5"、5.0 以及 Python 里 isinstance(True, int) == True 的布尔值 True/False
    rating: Annotated[int | None, Field(strict=True, ge=1, le=5, default=None)]

    started_at: date | None = None

    finished_at: date | None = None

    @model_validator(mode="after")
    def validate_date_order(self):
        """跨字段校验：两个日期都非空时，确保开始阅读日期不晚于完成阅读日期。"""
        # mode="after" 表示先等所有单字段校验和类型转换完成后，再通过 self 同时拿到两个字段做跨字段比对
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

    # 为什么不用默认 None？因为 PATCH 需要区分三种意图：
    # 1. 没传该字段 -> 保持 MISSING（model_dump(exclude_unset=True) 不包含它，保留数据库原值）
    # 2. 显式传 null -> 值为 None（清空该可空字段）
    # 3. 传具体值 -> 更新为新值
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
    """校验读书笔记局部更新请求体：title/content 不可清空，entry_id 支持三态（省略/传 null 解绑/传新 ID 改绑）。"""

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


class ChatSessionCreate(ForbidBaseModel):
    """校验新建会话请求体：title 可省略或传 null，传入时去空白且长度 1~200。"""

    title: (
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
        ]
        | None
    ) = None


class ChatSessionPublic(BaseModel):
    """对外公开的会话信息，将 ORM 的 id 映射为 session_id 并隐藏 user_id。"""

    model_config = ConfigDict(from_attributes=True)

    session_id: str = Field(validation_alias="id")
    title: str
    created_at: datetime
    updated_at: datetime


class ChatSessionListPublic(BaseModel):
    """当前用户的会话列表响应。"""

    model_config = ConfigDict(from_attributes=True)

    items: list[ChatSessionPublic]


class ChatMessageCreate(ForbidBaseModel):
    """校验发送聊天消息请求体：去首尾空白后至少包含 1 个字符。"""

    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatMessagePublic(BaseModel):
    """对外公开的单条聊天消息，将 ORM 的 id 映射为 message_id。"""

    model_config = ConfigDict(from_attributes=True)

    message_id: str = Field(validation_alias="id")
    session_id: str
    seq: int
    role: str
    content: str
    created_at: datetime


class ChatMessageListPublic(BaseModel):
    """指定会话的历史消息列表响应。"""

    model_config = ConfigDict(from_attributes=True)

    items: list[ChatMessagePublic]


class ChatTurnPublic(BaseModel):
    """单轮非流式对话响应：一次同时返回刚落库的用户提问与助手回复。"""

    model_config = ConfigDict(from_attributes=True)

    user_message: ChatMessagePublic
    assistant_message: ChatMessagePublic


class LlmCallLogPublic(BaseModel):
    """对外公开的单条 LLM 调用账本记录，映射 log_id 并隐藏 user_id。"""

    model_config = ConfigDict(from_attributes=True)

    log_id: str = Field(validation_alias="id")
    session_id: str | None = None
    assistant_message_id: str | None = None
    req_model: str
    res_model: str | None = None
    status: str
    finish_reason: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: int
    error_message: str | None
    created_at: datetime


class LlmCallLogListPublic(BaseModel):
    """当前用户的 LLM 调用流水列表响应。"""

    model_config = ConfigDict(from_attributes=True)

    items: list[LlmCallLogPublic]


KeyPoint = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]

SuggestedTag = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)
]


class NoteExtractData(ForbidBaseModel):
    """校验模型从读书笔记提取出的结构化书摘卡片，禁止额外未声明字段。"""

    summary: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    key_points: Annotated[list[KeyPoint], Field(min_length=1, max_length=5)]
    suggested_tags: Annotated[list[SuggestedTag], Field(min_length=1, max_length=5)]
    sentiment: Literal["positive", "neutral", "negative"]


class NoteExtractPublic(BaseModel):
    """读书笔记结构化提取接口响应：包含笔记 ID、校验后的结果与实际调用次数。"""

    note_id: str
    extract: NoteExtractData
    attempts: int


class NoteIndexPublic(BaseModel):
    """单篇读书笔记建立或更新向量索引后的公开响应。"""

    note_id: str
    document_id: str
    active_version: int
    chunk_count: int
    status: Literal["indexed", "updated", "skipped"]


class RagSearchRequest(ForbidBaseModel):
    """纯语义检索请求体：校验提问、返回条数上限与可选相似度门槛。"""

    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    # strict=True 禁止 true/"5" 混入，同时限制上限 20 防恶意拖垮查询
    top_k: Annotated[int, Field(default=5, ge=1, le=20, strict=True)]
    # 不加 strict=True：允许前端传整数 0 或 1 自动转为浮点
    min_score: Annotated[float, Field(ge=-1.0, le=1.0)] | None = None
    # 检索模式默认保持 "vector" 兼容旧接口契约；支持显式切换 "hybrid"（双路 RRF）或 "hybrid_rerank"（加精排）
    mode: RetrievalMode = "vector"


class RagChunkPublic(BaseModel):
    """对外公开的单条命中切片或权威引用卡片，隐藏 user_id。"""

    # 开启 from_attributes=True，可直接 model_validate(RetrievedChunk) 免去逐字段手抄
    model_config = ConfigDict(from_attributes=True)

    chunk_id: str
    document_id: str
    source_type: str
    source_id: str
    title: str
    chunk_index: int
    content: str
    score: float


class RagSearchPublic(BaseModel):
    """纯语义检索接口响应：回显清理后的 query 与按相似度降序排列的切片列表。"""

    query: str
    items: list[RagChunkPublic]


class RagAskRequest(ForbidBaseModel):
    """RAG 知识库问答请求体：喂给 LLM 的候选切片上限收紧至 10 防上下文膨胀。"""

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    # 喂给 LLM 上限收紧到 10（纯检索接口是 20），防止一次塞太多切片撑爆上下文与拖慢推理
    top_k: Annotated[int, Field(default=5, ge=1, le=10, strict=True)]
    min_score: Annotated[float, Field(ge=-1.0, le=1.0)] | None = None
    # 检索模式默认保持 "vector" 兼容旧接口契约；支持显式切换 "hybrid"（双路 RRF）或 "hybrid_rerank"（加精排）
    mode: RetrievalMode = "vector"


CitedChunkId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class RagAnswerData(ForbidBaseModel):
    """校验 LLM 返回的结构化 RAG 问答 JSON：模型只吐 chunk_id，不直接吐标题与原文。"""

    # strict=True 强制模型输出真实 JSON 布尔 true/false，防止把 "yes"/1 混成 True
    answered: Annotated[bool, Field(strict=True)]
    # 放宽到 2000 字以容纳跨段综合回答，避免模型答细一点就撞长度上限触发无谓重试
    answer: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    cited_chunk_ids: list[CitedChunkId]


class RagAskPublic(BaseModel):
    """RAG 问答接口最终响应：包含服务端白名单回绑后的权威引用与实际 LLM 调用次数。"""

    question: str

    answered: bool

    answer: str

    citations: list[RagChunkPublic]

    # 0 命中走短路拒答时为 0（一眼看出零 LLM 费用），正常调用为 1~MAX_ATTEMPTS
    attempts: int
