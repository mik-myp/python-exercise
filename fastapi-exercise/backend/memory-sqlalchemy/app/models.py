# SQLAlchemy 模型
from datetime import date, datetime
from uuid import uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class User(Base):
    """用户表：保存账号与密码哈希，用户名区分大小写唯一。"""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # collation="C"：采用字节序精确比较（严格区分大小写），不依赖不同操作系统/容器的默认区域排序规则
    username: Mapped[str] = mapped_column(
        String(50, collation="C"), nullable=False, unique=True
    )

    password_hash: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        CheckConstraint("char_length(username) >= 1", name="username_not_empty"),
        CheckConstraint(
            "char_length(password_hash) >= 1", name="password_hash_not_empty"
        ),
    )


class Book(Base):
    """共享书目表：按 (title, author) 组合唯一，供多个用户书架复用。"""

    __tablename__ = "books"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    title: Mapped[str] = mapped_column(String(200, collation="C"), nullable=False)
    author: Mapped[str] = mapped_column(String(100, collation="C"), nullable=False)

    __table_args__ = (
        UniqueConstraint("title", "author"),
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
        CheckConstraint("char_length(author) >= 1", name="author_not_empty"),
    )


class Tag(Base):
    """个人标签表：归属于单个用户，同一用户下标签名唯一。"""

    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(50, collation="C"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        CheckConstraint("char_length(name) >= 1", name="name_not_empty"),
    )


class BookshelfEntry(Base):
    """个人书架记录表：记录用户对某本书的阅读状态、评分与日期。"""

    __tablename__ = "bookshelf_entries"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    book_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("books.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="want"
    )
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    finished_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    __table_args__ = (
        UniqueConstraint("user_id", "book_id"),
        CheckConstraint(
            "status IN ('want', 'reading', 'finished')", name="status_valid"
        ),
        CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)", name="rating_range"
        ),
        CheckConstraint(
            "started_at IS NULL OR finished_at IS NULL OR started_at <= finished_at",
            name="date_order",
        ),
    )


class EntryTag(Base):
    """书架记录与标签的多对多关联表，任一侧删除时级联清理关联。"""

    __tablename__ = "entry_tags"

    # ondelete="CASCADE"：删除某条书架记录或某个标签时，自动级联清理中间关联行，但绝不删除对方主表和共享书目
    entry_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("bookshelf_entries.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True
    )


class ReadingNote(Base):
    """长篇读书笔记表：归属用户，可选关联书架记录。"""

    __tablename__ = "reading_notes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    # ondelete="SET NULL"：用户以后删除某条书架记录时，只把笔记上的关联外键置空，绝不连带把辛辛苦苦写的长篇笔记删掉
    entry_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("bookshelf_entries.id", ondelete="SET NULL"),
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
        CheckConstraint("char_length(content) >= 1", name="content_not_empty"),
    )


class ChatSession(Base):
    """聊天会话表：归属单个用户，保存会话标题与活跃时间。"""

    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, server_default="新对话"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    __table_args__ = (
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
    )


class ChatMessage(Base):
    """聊天消息表：按会话内 seq 顺序保存每条对话记录，删会话时级联清理。"""

    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )
    # 用于防止同一次请求里两条消息的顺序不乱：
    # 1. PostgreSQL 里的 now()（即 func.now()）返回的是当前事务的开始时间，而不是语句执行瞬间的时间
    # 2. 如果你在同一个事务里先后插入一条 user 消息和一条 assistant 消息，它们的 created_at 会一模一样，
    #    查询排序时数据库不保证谁在前谁在后，刷新页面可能出现“AI 回复跑到提问前面”的怪事
    # 3. 最省心的办法是给 chat_messages 加一个 seq（整数字段，同一会话里 1、2、3 递增），再加 UniqueConstraint("session_id", "seq") 防止撞号
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    __table_args__ = (
        CheckConstraint("seq >= 1", name="seq_positive"),
        CheckConstraint("char_length(content) >= 1", name="content_not_empty"),
        CheckConstraint(
            "role IN ('system', 'user', 'assistant', 'tool')", name="role_valid"
        ),
        UniqueConstraint("session_id", "seq"),
    )


class LlmCallLog(Base):
    """LLM 调用流水账本表：记录每次真实模型调用的耗时、token 与成败，删会话不删账单。"""

    __tablename__ = "llm_call_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # 归属用户始终非空，确保按用户统计调用量与配额时数据不丢失
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    # 关联会话与助手消息均可空且 SET NULL：支持非会话场景与失败留底，删会话级联删消息时不伤账本
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chat_sessions.id", ondelete="SET NULL")
    )
    assistant_message_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chat_messages.id", ondelete="SET NULL")
    )
    # 区分请求模型（如网关路由组 auto/...）与实际响应模型（失败时为空）
    req_model: Mapped[str] = mapped_column(String(100), nullable=False)
    res_model: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    # 停止原因与 token 消耗在拿不到完整响应时允许留空
    finish_reason: Mapped[str | None] = mapped_column(String(32))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    # 整次调用耗时（毫秒），无论成功或超时失败都能计算出来
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("char_length(req_model) >= 1", name="req_model_not_empty"),
        CheckConstraint("status IN ('ok', 'error')", name="status_valid"),
        CheckConstraint(
            "prompt_tokens IS NULL OR prompt_tokens >= 0", name="prompt_tokens_valid"
        ),
        CheckConstraint(
            "completion_tokens IS NULL OR completion_tokens >= 0",
            name="completion_tokens_valid",
        ),
        # 约束语义为耗时非负（沿用首版迁移中的约束名，不触发重建约束）
        CheckConstraint("latency_ms >= 0", name="latency_ms_not_empty"),
    )


class Document(Base):
    """知识库文档头表：统一登记不同来源文档的指纹与当前生效版本。"""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    # 多态来源组合（类似 TS 判别联合类型 { sourceType, sourceId }）：不给 source_id 设外键，方便未来扩展 markdown/pdf；
    # 代价是删源笔记时数据库不会自动级联删 Document，必须在 DELETE /notes/{id} 同事务里手动清理，防止留下幽灵切片
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[str] = mapped_column(String(36), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # 标题 + 正文 + 模型 + 切块参数的 SHA-256 指纹（固定 64 位）：任一变化即触发重算，未变直接跳过省 API 费
    content_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    # 当前对外生效的切片版本号（>= 1）：向量全部算完才开短事务写库，永不留“空壳草稿文档”
    active_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("user_id", "source_type", "source_id"),
        CheckConstraint("source_type IN ('reading_note')", name="source_type_valid"),
        CheckConstraint("char_length(source_id) >= 1", name="source_id_not_empty"),
        CheckConstraint("char_length(title) >= 1", name="title_not_empty"),
        CheckConstraint(
            "char_length(content_checksum) = 64", name="content_checksum_length"
        ),
        CheckConstraint("active_version >= 1", name="active_version_positive"),
    )


class DocumentChunk(Base):
    """知识库切片与向量表：保存文档某版本的分块原文与 1024 维 pgvector 向量。"""

    __tablename__ = "document_chunks"
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    # ondelete="CASCADE"：删掉父表 Document 时自动连根清除名下全部切片，绝不留孤儿幽灵块
    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    # 刻意冗余 user_id：在线检索直接扫本表算相似度时，能在单表 SQL 下推 WHERE user_id = :uid 强隔离过滤
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # 记录生成向量的模型名：不同模型坐标系不互通，严防跨模型混搜
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)
    # pgvector 原生 1024 维向量列（对应 bge-m3 维度）
    embedding: Mapped[list[float]] = mapped_column(Vector(1024), nullable=False)
    # “切好后的关键词 + 每个词出现的位置清单”，用来做精确词面匹配
    # 例如：
    #   1. 切片原文 content： "工单 INC-2026-0814 故障：延迟飙升，排查延迟。"
    #   2. 经过 build_tsvector_text(content) 切词后变成空格串： "inc20260814 工单 inc 2026 0814 故障 延迟 飙升 排查 延迟"
    #   3. PostgreSQL 执行 to_tsvector('simple', 上面那串) 后，写进 search_tsv 列的真实内容长这样：
    #      '0814':5 '2026':4 'inc':3 'inc20260814':1 '工单':2 '延迟':6,9 '排查':8 '故障':5 '飙升':7
    search_tsv: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        # 联合唯一带 version：既防同版本块号撞车，又允许更新事务内先插新版本块、再删旧版本块而不冲突
        UniqueConstraint("document_id", "version", "chunk_index"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint("chunk_index >= 0", name="chunk_index_non_negative"),
        CheckConstraint("char_length(content) >= 1", name="content_not_empty"),
        CheckConstraint(
            "char_length(embedding_model) >= 1", name="embedding_model_not_empty"
        ),
        # GIN 倒排索引（词 -> [行号列表]）：普通 B-Tree 只适合单值列排大小，TSVECTOR 多词集合必须显式指定 gin
        Index(
            "ix_document_chunks_search_tsv",
            "search_tsv",
            postgresql_using="gin",
        ),
    )
