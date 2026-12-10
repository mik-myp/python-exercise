"""RAG 离线入库与在线检索服务：内容指纹、切块、分批向量化、版本化入库与 pgvector 精确检索。"""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from openai import OpenAI
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import API_KEY, BASE_URL, EMBEDDING_MODEL
from app.models import Document, DocumentChunk, ReadingNote

EMBEDDING_DIM = 1024  # 向量模型的维度

DEFAULT_CHUNK_SIZE = 300  # 默认切块的大小

DEFAULT_CHUNK_OVERLAP = 60  # 默认切块可重叠的大小

EMBEDDING_BATCH_SIZE = 32  # 保护常量，对 /v1/embeddings 单次请求的 input 数组长度有硬上限（常见 32 或 64 条），超过直接返回 400

DEFAULT_TOP_K = 5  # 默认检索后返回 top_k 条（兼顾召回覆盖面与下游 LLM 上下文预算）


@dataclass
class IndexNoteResult:
    """单篇读书笔记建索引后的执行摘要。"""

    document_id: str
    active_version: int
    chunk_count: int
    status: Literal["indexed", "updated", "skipped"]


@dataclass
class RetrievedChunk:
    """单条检索命中的切片摘要（纯 Python 数据，与 ORM Session 脱钩）。"""

    chunk_id: str
    document_id: str
    source_type: str
    source_id: str
    title: str
    chunk_index: int
    content: str
    score: float


def compute_document_checksum(
    title: str,
    content: str,
    embedding_model: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> str:
    """计算文档内容与切块/向量配置的 SHA-256 指纹（固定 64 位十六进制）。"""
    # 把模型名与切块参数一并算进指纹：即使正文一字未改，换模型或调切块宽也会自动失效并触发重建
    arg_dict = {
        "title": title,
        "content": content,
        "embedding_model": embedding_model,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
    }

    # 用 JSON 序列化 + sort_keys=True（类比 JS JSON.stringify），防止 "笔记\n\n第一段"+"第二段" 与 "笔记"+"第一段\n\n第二段" 拼接碰撞
    arg_str = json.dumps(arg_dict, ensure_ascii=False, sort_keys=True)

    return hashlib.sha256(arg_str.encode("utf-8")).hexdigest()


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """按固定长度与重叠窗口切分文本，返回非空文本块列表。"""

    # 检验参数，避免不合法参数
    # 如果 chunk_overlap >= chunk_size，就会出现 step <= 0，下面的循环会一直卡死
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "参数非法：要求 chunk_size > 0 且 0 <= chunk_overlap < chunk_size"
        )

    # 去掉首尾空白；纯空白文本直接早退返回空列表
    cleaned = text.strip()

    if not cleaned:
        return []

    # 窗口每次向右滑动的距离（例如块宽 4、重叠 1 -> 每次前进 3 格）
    step = chunk_size - chunk_overlap
    start_index = 0
    chunks: list[str] = []

    while start_index < len(cleaned):
        end_index = start_index + chunk_size

        chunk = cleaned[start_index:end_index].strip()
        if chunk:
            chunks.append(chunk)
        # 分块结束后，判断末尾下标是否超过总长度，超过就不再继续循环
        if end_index >= len(cleaned):
            break

        start_index += step

    return chunks


def embed_texts(
    texts: list[str],
    *,
    model: str | None = None,
) -> list[list[float]]:
    """分批调用 Embedding 模型，校验返回条数与向量维度，按输入顺序返回向量列表。"""
    # 空列表直接早退，省掉配置检查与无意义 HTTP 请求（很多厂商对空 input 直接返 400）
    if not texts:
        return []

    result = []

    target_model = model or EMBEDDING_MODEL

    if not BASE_URL or not API_KEY or not target_model:
        raise RuntimeError(
            "请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_EMBEDDING_MODEL"
        )

    # 在循环外建一次客户端复用连接；max_retries=0 关闭 SDK 黑盒重试保持故障可控
    with OpenAI(
        base_url=BASE_URL,
        api_key=API_KEY,
        timeout=60.0,
        max_retries=0,
    ) as client:
        # 按照 EMBEDDING_BATCH_SIZE 大小分批进行向量化（类似 JS for (let start = 0; start < len; start += 32)）
        for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = texts[start : start + EMBEDDING_BATCH_SIZE]

            resp = client.embeddings.create(
                model=target_model,
                input=batch,
            )

            # 协议不保证返回顺序，必须按 item.index 排回输入顺序，防止正文与向量错位
            vectors_data = sorted(resp.data, key=lambda item: item.index)

            # 防止上游少吐数据导致文字和向量错位
            if len(vectors_data) != len(batch):
                raise RuntimeError("向量化长度不一致")

            for item in vectors_data:
                # 防止配错模型维度
                if len(item.embedding) != EMBEDDING_DIM:
                    raise ValueError("模型维度不一致")

                result.append(item.embedding)

        return result


def index_reading_note(
    db: Session,
    note: ReadingNote,
    *,
    model: str | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> IndexNoteResult:
    """将单篇读书笔记切块、向量化并增量写入 pgvector（未变跳过，改动原子切换版本）。"""
    target_model = model or EMBEDDING_MODEL

    if not target_model:
        raise RuntimeError("请先在 .env 中配置 LLM_EMBEDDING_MODEL")

    # 提前解包，后续在执行耗时的 embed_texts(...) 时，需要先执行 db.rollback() 结束只读事务，绝不占着数据库事务等外部网络响应
    note_id = note.id

    user_id = note.user_id

    title = note.title

    content = note.content

    # 计算新指纹
    new_checksum = compute_document_checksum(
        title=title,
        content=content,
        embedding_model=target_model,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    # 查询是否存在记录
    existing_doc = db.scalar(
        select(Document).where(
            Document.user_id == user_id,
            Document.source_id == note_id,
            Document.source_type == "reading_note",
        )
    )

    if not existing_doc:
        # 不存在 -> 释放事务 -> 切块 + 调 API 进行向量化 → 短写事务插入 Document 表和 DocumentChunk 表中
        db.rollback()

        chunks = split_text(content, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

        if not chunks:
            raise ValueError("笔记内容为空，无法建立索引")

        vectors = embed_texts(chunks, model=target_model)

        document = Document(
            user_id=user_id,
            source_type="reading_note",
            source_id=note_id,
            title=title,
            content_checksum=new_checksum,
            active_version=1,
        )

        # 复用传入的 db 自动开新短写事务（绝不另开 SessionLocal()，否则会绕开测试库 SAVEPOINT 隔离并撞外键）
        db.add(document)

        # 先 flush 让父表行落入当前事务，确保子表外键指向 document.id 时不会撞顺序问题
        db.flush()

        document_chunks = [
            DocumentChunk(
                document_id=document.id,
                user_id=user_id,
                version=1,
                chunk_index=index,
                content=chunks[index],
                embedding_model=target_model,
                embedding=vector,
            )
            for index, vector in enumerate(vectors)
        ]

        db.add_all(document_chunks)

        db.commit()

        return IndexNoteResult(
            document_id=document.id,
            active_version=1,
            chunk_count=len(vectors),
            status="indexed",
        )
    else:
        # 该笔记被向量化并存入数据库中过
        # 还是提前解包
        existing_doc_id = existing_doc.id
        existing_doc_active_version = existing_doc.active_version

        # 1. 如果 existing_doc.content_checksum == new_checksum → 释放读事务 → 直接跳过（0 次 API）
        if existing_doc.content_checksum == new_checksum:
            chunk_count = (
                db.scalar(
                    select(func.count())
                    .select_from(DocumentChunk)
                    .where(
                        DocumentChunk.document_id == existing_doc_id,
                        DocumentChunk.version == existing_doc_active_version,
                    )
                )
                or 0
            )

            # 顺手结束只读事务，保证三条分支返回时 db 上都不挂未结束事务；
            # 下方返回值必须用提前解包好的纯变量，绝不再读 existing_doc.active_version（会触发 SELECT 重开事务）
            db.rollback()

            return IndexNoteResult(
                document_id=existing_doc_id,
                active_version=existing_doc_active_version,
                chunk_count=chunk_count,
                status="skipped",
            )
        else:
            # 2. 如果 existing_doc.checksum != new_checksum → 释放读事务 → 切块 + 调 API 进行向量化 → 版本号 +1，短写事务更新 Document、删 DocumentChunk 中 version != 新版本
            db.rollback()

            chunks = split_text(
                content, chunk_size=chunk_size, chunk_overlap=chunk_overlap
            )

            if not chunks:
                raise ValueError("笔记内容为空，无法建立索引")

            vectors = embed_texts(chunks, model=target_model)

            next_active_version = existing_doc_active_version + 1

            document = db.get(Document, existing_doc_id)
            # 空值守卫
            if document is None:
                raise RuntimeError("文档在索引期间已被删除")

            # 更新 Document，无需插入再删除（新建同来源行会立刻撞 UNIQUE(user_id, source_type, source_id) 且改掉 document_id）
            document.title = title
            document.content_checksum = new_checksum
            document.active_version = next_active_version
            document.updated_at = datetime.now(UTC)

            # DocumentChunk 需要先插入新版本再删除旧版本（用一条 SQL 批量删除，Session 没有 delete_all）
            document_chunks = [
                DocumentChunk(
                    document_id=document.id,
                    user_id=user_id,
                    version=next_active_version,
                    chunk_index=index,
                    content=chunks[index],
                    embedding_model=target_model,
                    embedding=vector,
                )
                for index, vector in enumerate(vectors)
            ]

            db.add_all(document_chunks)

            db.execute(
                delete(DocumentChunk).where(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.version != next_active_version,
                )
            )

            db.commit()

            return IndexNoteResult(
                document_id=document.id,
                active_version=next_active_version,
                chunk_count=len(vectors),
                status="updated",
            )


def search_user_chunks(
    db: Session,
    user_id: str,
    query: str,
    *,
    top_k: int = DEFAULT_TOP_K,
    min_score: float | None = None,
    model: str | None = None,
) -> list[RetrievedChunk]:
    """按语义余弦距离检索当前用户生效版本的 Top-K 切片（SQL 层强隔离下推）。"""
    # 参数非法时直接报错，不静默返回 []（否则上层会误判成“知识库无命中”，掩盖调用方 Bug）
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    # 余弦相似度范围 [-1, 1]（1 完全同向，0 正交无关，-1 完全相反）；超出区间直接报 422
    if min_score is not None and (min_score < -1.0 or min_score > 1.0):
        raise ValueError("余弦相似度不可能超出 [-1, 1]")

    cleaned_query = query.strip()

    # 纯空白提问直接早退：零 Embedding API 调用、零查库，避免用无意义空白向量查出假命中
    if not cleaned_query:
        return []

    target_model = model or EMBEDDING_MODEL

    if not target_model:
        raise RuntimeError("请先在 .env 中配置 LLM_EMBEDDING_MODEL")

    # 计算 问题 向量（刻意放在任何 db 查询之前，此时未开启数据库事务，绝不占着连接等外部 API）
    query_vector = embed_texts([cleaned_query], model=target_model)[0]

    # 开始进行向量检索

    # 拼装余弦距离 SQL 表达式（对应 pgvector 的 <=> 运算符，范围 0~2，越小越近）：
    # 注意这里并不会在 Python 里遍历全表计算！它只是造了一个 SQL 公式积木（类似 JS 提前拼好模板字符串），
    # 存成变量方便在 select(...) 与 order_by(...) 里复用；真正执行时 PostgreSQL 会先跑 WHERE 筛出
    # 当前用户、同模型、当前生效版本的切片，再只对这些合法候选行计算与 query_vector 的余弦距离
    distance_expr = DocumentChunk.embedding.cosine_distance(query_vector)

    # JOIN Document + WHERE 三道闸门（必须在 SQL 层先筛干净，再 ORDER BY + LIMIT，绝不能捞出来在 Python 里 filter）：
    #   DocumentChunk.user_id == user_id（并且 Document.user_id == user_id 双重保险，绝不碰别人数据）
    #   DocumentChunk.embedding_model == target_model（锁死同一坐标系）
    #   DocumentChunk.version == Document.active_version（只认当前生效版本，防新旧混出）

    stmt = (
        select(DocumentChunk, Document, distance_expr)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(
            Document.user_id == user_id,
            DocumentChunk.user_id == user_id,
            DocumentChunk.embedding_model == target_model,
            DocumentChunk.version == Document.active_version,
        )
    )

    # 根据 score = 1.0 - distance，score >= min_score 等价于 distance <= 1.0 - min_score（如 min_score=0.4 -> distance <= 0.6）；
    # 注意 SQLAlchemy 的 Select 对象不可变（类似 JS arr.filter 不会原地改数组），必须用 stmt = stmt.where(...) 接住返回值，否则门槛静默失效
    if min_score is not None:
        stmt = stmt.where(distance_expr <= 1.0 - min_score)

    # 次级排序 DocumentChunk.id.asc() 防同分抖动：两条切片距离完全相等时仍保证每次返回顺序 100% 确定
    rows = db.execute(
        stmt.order_by(distance_expr.asc(), DocumentChunk.id.asc()).limit(top_k)
    ).all()

    # 必须在 db.rollback() 之前把 ORM 字段全部解包进纯 Python dataclass，否则 rollback 后对象过期会重新发 SELECT 重开事务
    result = [
        RetrievedChunk(
            chunk_id=document_chunk.id,
            document_id=document.id,
            source_type=document.source_type,
            source_id=document.source_id,
            title=document.title,
            chunk_index=document_chunk.chunk_index,
            content=document_chunk.content,
            # 返回给上层时把距离换算成直觉分数：score = 1.0 - distance（范围 -1~1，越大越像）
            score=1.0 - float(distance),
        )
        for (document_chunk, document, distance) in rows
    ]

    # 顺手结束只读事务，归还连接池状态，保证调用方拿到返回后 db 上不挂未结束事务
    db.rollback()

    return result
