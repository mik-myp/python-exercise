"""RAG 离线入库与在线检索服务：内容指纹、切块、分批向量化、版本化入库、pgvector 向量检索、PG 全文倒排与 RRF 混合检索。"""

import hashlib  # noqa: I001
import json
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Literal

from openai import OpenAI
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import API_KEY, BASE_URL, EMBEDDING_MODEL
from app.models import Document, DocumentChunk, ReadingNote
from app.services.chunking import (
    CHUNK_STRATEGY_V1,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    build_contextual_chunks,
    split_text as split_text,  # 显式重导出（PEP 484 约定），保持旧代码与单测兼容且防格式化工具误删  # noqa: PLC0414
)
from app.services.lexical import (
    LEXICAL_STRATEGY_V1,
    build_tsvector_text,
    build_or_tsquery,
)

EMBEDDING_DIM = 1024  # 向量模型的维度


EMBEDDING_BATCH_SIZE = 32  # 保护常量，对 /v1/embeddings 单次请求的 input 数组长度有硬上限（常见 32 或 64 条），超过直接返回 400

DEFAULT_TOP_K = 5  # 默认检索后返回 top_k 条（兼顾召回覆盖面与下游 LLM 上下文预算）

DEFAULT_RRF_K = 60  # RRF 排名平滑常数，防止单路第 1 名权重过大碾压双路稳健命中

MIN_HYBRID_CANDIDATE_K = 20  # 混合检索单路最小候选池宽度，保证漏斗上宽下窄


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
    chunk_strategy: str = CHUNK_STRATEGY_V1,  # 切块策略版本标识：升级切块算法时即使正文未改也会自动失效重建
    lexical_strategy: str = LEXICAL_STRATEGY_V1,  # 全文分词索引策略版本：分词规则升级时联动指纹自动重建
) -> str:
    """计算文档内容与切块/向量配置的 SHA-256 指纹（固定 64 位十六进制）。"""
    # 把模型名与切块参数一并算进指纹：即使正文一字未改，换模型或调切块宽也会自动失效并触发重建
    arg_dict = {
        "title": title,
        "content": content,
        "embedding_model": embedding_model,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "chunk_strategy": chunk_strategy,
        "lexical_strategy": lexical_strategy,
    }

    # 用 JSON 序列化 + sort_keys=True（类比 JS JSON.stringify），防止 "笔记\n\n第一段"+"第二段" 与 "笔记"+"第一段\n\n第二段" 拼接碰撞
    arg_str = json.dumps(arg_dict, ensure_ascii=False, sort_keys=True)

    return hashlib.sha256(arg_str.encode("utf-8")).hexdigest()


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
        chunk_strategy=CHUNK_STRATEGY_V1,
        lexical_strategy=LEXICAL_STRATEGY_V1,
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

        chunks = build_contextual_chunks(
            title=title,
            content=content,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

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
                search_tsv=func.to_tsvector(
                    "simple", build_tsvector_text(chunks[index])
                ),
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

            chunks = build_contextual_chunks(
                title=title,
                content=content,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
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
                    search_tsv=func.to_tsvector(
                        "simple", build_tsvector_text(chunks[index])
                    ),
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


def search_user_chunks_lexical(
    db: Session,
    user_id: str,
    query: str,
    *,
    top_k: int = DEFAULT_TOP_K,  # 最多返回几条词面最匹配的切片
) -> list[RetrievedChunk]:
    """按 PostgreSQL 全文倒排索引（search_tsv + GIN）检索当前用户生效版本的 Top-K 切片。"""
    # 1. 参数校验：非法 top_k 直接抛错，绝不静默返回 [] 掩盖调用方 Bug
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    # 2. 把用户问句转成安全 OR 查询串（例："工单 INC-2026-0814 延迟" -> "inc20260814 | 工单 | inc | 2026 | 0814 | 延迟"）
    #    如果用户只打了空白或全停用词（如 "的 是 ？？？"），会得到空串 ""，直接早退省掉一次查库
    or_tsquery_text = build_or_tsquery(query=query)
    if or_tsquery_text == "":
        return []

    # 3. 拼装 PostgreSQL 全文检索 SQL 积木（全程在本地数据库执行，零外部模型费用）
    #    - tsquery_sql：把上面拼好的 OR 字符串交给 PG 解析成 tsquery 对象
    #    - lexical_rank_sql：调用 PG 内置 ts_rank_cd，按“命中词频 + 覆盖密度”打分（范围 >= 0，越大越相关，与向量距离方向相反）
    tsquery_sql = func.to_tsquery("simple", or_tsquery_text)
    lexical_rank_sql = func.ts_rank_cd(DocumentChunk.search_tsv, tsquery_sql)

    # 4. SQL 四道闸门下推（必须先在数据库里过滤干净，再 ORDER BY + LIMIT，绝不捞回 Python 后过滤）：
    #    - 闸门 1 & 2：Document.user_id 与 DocumentChunk.user_id 双重锁死当前用户，绝不泄漏别人笔记
    #    - 闸门 3：DocumentChunk.version == Document.active_version，只认当前生效版本，不混出旧版幽灵块
    #    - 闸门 4：search_tsv @@ tsquery_sql，走 GIN 倒排索引秒级筛选（同时天然跳过 search_tsv 为 NULL 的历史未重建行）
    stmt = (
        select(DocumentChunk, Document, lexical_rank_sql)
        .join(Document, DocumentChunk.document_id == Document.id)
        .where(
            Document.user_id == user_id,
            DocumentChunk.user_id == user_id,
            DocumentChunk.version == Document.active_version,
            DocumentChunk.search_tsv.bool_op("@@")(tsquery_sql),
        )
        # 按全文相关性降序排；分数完全一样时按 chunk.id 升序稳定破平局
        .order_by(lexical_rank_sql.desc(), DocumentChunk.id.asc())
        .limit(top_k)
    )

    matched_rows = db.execute(stmt).all()

    # 5. 在 db.rollback() 之前把 ORM 字段全部解包进纯 Python dataclass（与数据库连接彻底脱钩）
    #    踩过的坑：如果在 rollback() 之后再去读 ORM 对象属性（如 document_chunk.id），SQLAlchemy 会悄悄重发 SELECT 重新打开事务
    lexical_chunks = [
        RetrievedChunk(
            chunk_id=document_chunk.id,
            document_id=document.id,
            source_type=document.source_type,
            source_id=document.source_id,
            title=document.title,
            chunk_index=document_chunk.chunk_index,
            content=document_chunk.content,
            score=float(rank_score),  # ts_rank_cd 分数，范围 >= 0，越大越相关
        )
        for document_chunk, document, rank_score in matched_rows
    ]

    # 6. 主动结束只读事务、把连接归还连接池：防止后续调用外部 Rerank/LLM HTTP 接口时，数据库连接一直挂成 idle in transaction
    db.rollback()

    return lexical_chunks


def rrf_fuse(
    *ranked_lists: list[RetrievedChunk],  # 多路已排好序的候选榜单（如：向量榜, 全文榜；未来 Multi-Query 也能传 3 路、5 路）
    k: int = DEFAULT_RRF_K,  # 平滑常数（行业经典 60）：防止某一路的第 1 名分差过大直接碾压两路都稳健命中的切片
    top_k: int | None = None,  # 融合后最多保留前几条；None 表示全部返回不截断
) -> list[RetrievedChunk]:
    """用 RRF（Reciprocal Rank Fusion）合并多路排序榜单，按融合分降序返回去重后的切片列表。"""
    # 为什么要用 RRF 而不是把向量分和全文分直接相加？
    #   向量余弦分在 [-1, 1]，全文 ts_rank_cd 分在 [0, +∞)，两路分数尺度和分布完全不兼容，直接相加会被大尺度那一路碾压。
    #   RRF 干脆扔掉原始分数，只看各路名次：单路得分 = 1 / (k + 名次)，同一切片在多路都上榜就把各路得分累加起来！

    if k <= 0:
        raise ValueError("k 必须大于 0")

    if top_k is not None and top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    # 1. 跨路共享的两个字典（定义在两层循环外面，实现“每扫完一路就往同一个总账本里累加”）：
    #    - rrf_score_by_chunk_id：总得分账本 {chunk_id: 累加后的 RRF 分数}
    #    - chunk_by_id：元数据底板 {chunk_id: 对应的 RetrievedChunk}，方便最后重新组装返回列表
    rrf_score_by_chunk_id: dict[str, float] = {}
    chunk_by_id: dict[str, RetrievedChunk] = {}

    # 2. 逐路遍历每一张榜单（*ranked_lists 类比 JS 剩余参数 ...rankedLists）
    for ranked_list in ranked_lists:
        # 每进一条新榜单都新建一个去重集合，防止单路内部意外出现重复 chunk_id 被白白加两次分
        seen_chunk_ids_in_this_list: set[str] = set()

        # 名次 rank 必须从 1 开始（start=1）：第 1 名 1/(60+1)，第 2 名 1/(60+2)
        # 踩过的坑：漏写 start=1 会从 0 开始，把第 1 名错算成 1/60
        for rank, chunk in enumerate(ranked_list, start=1):
            if chunk.chunk_id in seen_chunk_ids_in_this_list:
                continue
            seen_chunk_ids_in_this_list.add(chunk.chunk_id)

            # 假数据手算例子（k=60）：
            #   - 切片 c1 在向量排 #2、全文排 #1 -> 1/62 + 1/61 = 0.03252
            #   - 切片 c2 只在向量排 #1、全文没进榜 -> 1/61 = 0.01639
            #   结果：两路都命中的 c1 稳稳反超只靠单路的 c2！
            rrf_score_by_chunk_id[chunk.chunk_id] = (
                rrf_score_by_chunk_id.get(chunk.chunk_id, 0.0) + 1 / (k + rank)
            )
            chunk_by_id.setdefault(chunk.chunk_id, chunk)

    # 3. 用 dataclasses.replace 复制出新对象并换上新的 RRF 融合分（绝不原地改入参 chunk.score，保持纯函数无副作用）
    fused_chunks = [
        replace(chunk_by_id[chunk_id], score=rrf_score)
        for chunk_id, rrf_score in rrf_score_by_chunk_id.items()
    ]

    # 4. 必须按 RRF 融合分降序重新排序！同分时按 chunk_id 升序确定性破平局
    #    例：切片 a（向量#1+全文#2）和切片 b（向量#2+全文#1）总分完全相等，按 chunk_id 升序确保每次结果顺序一致
    fused_chunks.sort(key=lambda item: (-item.score, item.chunk_id))

    if top_k is not None:
        return fused_chunks[:top_k]

    return fused_chunks


def search_user_chunks_hybrid(
    db: Session,
    user_id: str,
    query: str,
    *,
    top_k: int = DEFAULT_TOP_K,  # 融合完成后最终要返回几条
    candidate_k: int | None = None,  # 可选：手动指定每路先捞几条；None 时自动按 max(top_k*3, 20) 放大候选池
    min_score: float | None = None,  # 向量余弦相似度门槛（[-1, 1]），仅用于向量路过滤！
    model: str | None = None,  # 指定 Embedding 模型，None 时读取 .env 的 LLM_EMBEDDING_MODEL
    rrf_k: int = DEFAULT_RRF_K,  # RRF 平滑常数，默认 60
) -> list[RetrievedChunk]:
    """向量 + 全文双路扩大候选池召回，再用 RRF 融合截断返回 Top-K 切片。"""
    # 1. 参数守卫
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")
    if rrf_k <= 0:
        raise ValueError("rrf_k 必须大于 0")
    if candidate_k is not None and candidate_k <= 0:
        raise ValueError("candidate_k 必须大于 0")
    if min_score is not None and (min_score < -1.0 or min_score > 1.0):
        raise ValueError("余弦相似度不可能超出 [-1, 1]")

    # 2. 纯空白提问直接早退：省掉 Embedding 外部 API 费用与两次查库
    cleaned_query = query.strip()
    if cleaned_query == "":
        return []

    # 3. 决定每路粗排先捞几条（遵循“漏斗上宽下窄”原则）：
    #    例：最终要 top_k=5，如果两路都只捞 5 条，那排在向量第 8 名的精确工单切片根本没机会进 RRF 复试；
    #    因此默认每路至少捞 max(5*3, 20) = 20 条，给后面的 RRF 留足“翻盘池”
    if candidate_k is None:
        per_branch_limit = max(top_k * 3, MIN_HYBRID_CANDIDATE_K)
    else:
        per_branch_limit = max(candidate_k, top_k)

    # 4. 第 1 路（语义向量路）：擅长“意思相近但用词不同”的召回
    #    【关键坑点】min_score 是余弦相似度（通常传 0.3~0.6），只能透传给向量路做前置过滤，
    #    绝不能拿去过滤 RRF 融合后的分数！因为 RRF 就算两路都拿第 1 名，总分最高也只有 1/61 + 1/61 ≈ 0.0328，
    #    如果拿 min_score=0.3 去滤 RRF 结果，会把所有命中一刀全杀光变成空列表！
    vector_candidates = search_user_chunks(
        db,
        user_id,
        cleaned_query,
        top_k=per_branch_limit,
        min_score=min_score,
        model=model,
    )

    # 5. 第 2 路（中文全文倒排路）：擅长精确工单号、错误码、配置参数名（零额外模型费用）
    lexical_candidates = search_user_chunks_lexical(
        db,
        user_id,
        cleaned_query,
        top_k=per_branch_limit,
    )

    # 6. 用 RRF 把两路候选池合并、去重、重排，再截出最终 top_k 条
    return rrf_fuse(vector_candidates, lexical_candidates, k=rrf_k, top_k=top_k)
