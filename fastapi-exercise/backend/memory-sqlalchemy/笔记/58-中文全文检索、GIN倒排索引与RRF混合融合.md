# Memory v2 · 58：中文全文检索、GIN 倒排索引与 RRF 混合融合

最近更新：2026-12-17

RAG v1 把结构分块与上下文前缀做扎实后，40 题考卷总通过率冲到了 100%，但 `Q-20`（精确工单号 `INC-2026-0814`）依然卡在第 2 名（`RR = 0.5`）。本篇讲清纯向量检索对精确词面的天然短板、如何用 `jieba` + PostgreSQL 原生 `TSVECTOR` / `GIN` 倒排索引补齐中文词法检索，以及如何用 RRF 无量纲融合多路候选榜单。

---

## 1. 为什么纯向量治不好精确工单号？

稠密向量（Embedding）的强项是理解**语义相近**：用户问“接口变慢怎么查”，笔记写“延迟抖动排障指南”，即便字面完全不同也能高分命中。

但它有一个天然盲区：把 `INC-2026-0814`、`ERR-K8S-137`、`innodb_lock_wait_timeout` 这类无语义或低频专有编号压缩成 1024 维浮点数后，向量空间里很难把“精确包含这个工单号”与“泛泛谈延迟排查”拉开明显距离。

在我们的 40 题考卷里，这就是实打实发生的现象：

- 提问：`"工单 INC-2026-0814 的故障根因和修复前后的延迟变化是什么？"`
- 向量路：`#1` 给了聊通用排障套路的笔记，`#2` 才轮到写着 `INC-2026-0814` 的真故障复盘。

解决办法不是换掉向量，而是补上第二条专门负责**精确字面匹配**的检索路——**全文检索（Lexical Search）**，两路并行召回后再合并。

---

## 2. 中文词法检索原理：`search_tsv` 与 GIN 倒排索引

### 为什么不能把原文直接丢给 PostgreSQL `to_tsvector('simple', 原文)`？

本地 `pgvector/pgvector:pg17` 镜像自带原生全文检索，但没有 `zhparser` / `pg_jieba` 等中文分词插件。默认 `simple` 配置只按**空格和英文标点**切词，直接塞原文会连踩两个坑：

1. **中文没有空格**：`"工单故障延迟飙升"` 会被当成一整坨超长单字词存进去，用户只搜 `"延迟"` 根本匹配不到。
2. **连字符编号被拆成负数**：PostgreSQL 默认把 `"INC-2026-0814"` 解析成 `'inc':1 '-2026':2 '-0814':3`（带负号的整数！）。

因此，我们在 Python 侧引入 `jieba` 做确定性预处理，把切好的纯安全词元用空格拼起来，再交给 PostgreSQL 的 `to_tsvector('simple', ...)`。

### 用 1 条假数据看清 `search_tsv` 里面存什么

假设切片原文为：`"工单 INC-2026-0814 故障：延迟飙升，排查延迟。"`

1. **提取复合编号并压扁前置**：`inc-2026-0814` → `inc20260814`。
2. **`jieba.cut_for_search` 切词 + 去停用词**：得到空格拼接串 `"inc20260814 工单 inc 2026 0814 故障 延迟 飙升 排查 延迟"`。
3. **PostgreSQL 执行 `to_tsvector('simple', 上面那串)`**：写入 `search_tsv` 列的真实结构是**词袋 + 位置清单**：

```text
'0814':5 '2026':4 'inc':3 'inc20260814':1 '工单':2 '延迟':6,9 '排查':8 '故障':5 '飙升':7
```

> **为什么入库不去重、查询必须保序去重？**
> 入库保留词频（如 `'延迟':6,9`），PostgreSQL 的 `ts_rank_cd` 才知道这篇切片反复在讲“延迟”，给它更高分；而在线查询如果把 `"延迟 | 延迟"` 写两遍，会导致重复计分且浪费索引查询。

### B-Tree vs GIN 索引直觉对比

| 维度 | B-Tree 索引（默认索引） | GIN 倒排索引（Generalized Inverted Index） |
| :--- | :--- | :--- |
| **适合的列类型** | 单值列（`id`、`user_id`、`created_at`） | 多值/集合列（`TSVECTOR` 词袋、`JSONB`、数组） |
| **底层组织方式** | 按大小有序分层的平衡树，一路比大小缩小范围 | 像书末的**关键词索引表**，记录 `词 -> [包含它的行号列表]` |
| **类比前端/JS** | 有序数组做二分查找 | `Map<string, RowId[]>` 倒排哈希/词典 |
| **查询过程** | 查 `id = 'u1'` 时顺树枝定位单行 | 查 `inc20260814 | 延迟` 时直接拿词查出对应行号并集 |

---

## 3. 词法服务完整源码：[app/services/lexical.py](../app/services/lexical.py)

本步首次新建 `app/services/lexical.py`，统一负责入库文本分词与查询 `OR` 表达式构造（两者共用同一套 `tokenize_for_search`，确保“存进去的词”和“查出来的词”完全同口径）：

```python
"""中文全文检索词法服务：jieba 搜索引擎分词、复合编号保真与 PostgreSQL simple tsvector/tsquery 构造。"""

import re

import jieba

# 1. 复合编号/参数名正则（作用在全部转小写后的文本上）
#    例如：inc-2026-0814、innodb_lock_wait_timeout、err-k8s-137、v1.2、api/v2
#    为什么要单独捞？因为 PostgreSQL 默认碰到 "-" 会把 "-2026" 解析成负数，也会把参数名拆散
COMPOUND_CODE_PATTERN = re.compile(r"[a-z0-9]+(?:[-_./][a-z0-9]+)+")

# 2. 合法词元白名单：只允许纯数字、小写英文字母、中文汉字
#    好处是一石二鸟：既清掉标点空格，又天然挡住 PG to_tsquery 的语法符号（如 &, |, !, :, ', ()），防止用户输入把 SQL 查炸
VALID_TOKEN_PATTERN = re.compile(r"^[0-9a-z\u4e00-\u9fff]+$")

# 3. 停用词表（高频但毫无区分度的虚词）
#    原因：我们的查询是 OR 拼接，如果把 "的/是/在" 放进查询串，几乎每条切片都有 "的"，
#    会导致 GIN 倒排索引几乎命中心全表，既拖慢速度又把无关切片拉进候选池
SEARCH_STOPWORDS: frozenset[str] = frozenset(
    {
        "的",
        "了",
        "和",
        "是",
        "在",
        "有",
        "与",
        "及",
        "对",
        "中",
        "为",
        "什么",
        "哪些",
        "如何",
        "怎么",
        "吗",
        "呢",
        "啊",
        "the",
        "a",
        "an",
        "is",
        "are",
        "of",
        "to",
        "in",
        "for",
        "and",
        "or",
    }
)

# 单次全文查询最多拼接 32 个去重词元：防止用户粘贴一整段 500 字长文时拼出上百个 OR 拖垮 GIN 索引
MAX_QUERY_TOKENS = 32

# 全文分词策略版本号：纳入文档 SHA-256 指纹，将来修改停用词或分词规则时，旧笔记无需改正文也能自动重建 search_tsv
LEXICAL_STRATEGY_V1 = "jieba_simple_v1"


def tokenize_for_search(
    text: str,  # 原始笔记切片正文，或用户输入的原始问句
) -> list[str]:
    """将中英文文本切分为适用于 PostgreSQL simple tsvector 的安全词元列表（保留词频、保留复合编号）。"""

    # 1. 统一去掉首尾空白并转小写（让 "INC-2026-0814" 和 "inc-2026-0814" 命中同一个词元）；空串直接返回 []
    normalized_text = text.strip().lower()
    if not normalized_text:
        return []

    tokens: list[str] = []

    # 2. 先提取全部复合编号并“压扁”去分隔符（例如 "inc-2026-0814" -> "inc20260814"），放进列表最前面
    #    先将复合编号放在前面处理的原因是：防止在后续进行在线查库（build_or_tsquery）时，
    #    超过 MAX_QUERY_TOKENS（32 个去重词元）的长提问在进行截取把排在末尾的精确工单号给一刀砍掉了
    raw_compound_codes: list[str] = COMPOUND_CODE_PATTERN.findall(normalized_text)
    for raw_code in raw_compound_codes:
        compact_code = (
            raw_code.replace("-", "")
            .replace("_", "")
            .replace(".", "")
            .replace("/", "")
        )
        if compact_code and compact_code not in SEARCH_STOPWORDS:
            tokens.append(compact_code)

    # 3. 再用 jieba 搜索引擎模式切分整段正文（会把长词同时再拆细，提高召回率，如 "连接池" -> "连接"、"池"、"连接池"）
    #    只放行符合白名单（纯数字/小写英文/中文）且不在停用词表里的词元
    #    例："工单 INC-2026-0814 的故障" -> ["inc20260814", "工单", "inc", "2026", "0814", "故障"]
    for raw_token in jieba.cut_for_search(normalized_text):
        cleaned_token = raw_token.strip()
        if (
            VALID_TOKEN_PATTERN.fullmatch(cleaned_token)
            and cleaned_token not in SEARCH_STOPWORDS
        ):
            tokens.append(cleaned_token)

    return tokens


def build_tsvector_text(
    text: str,  # 待写入 document_chunks.search_tsv 的单条切片正文
) -> str:
    """将正文分词后以单空格拼接，供 PostgreSQL to_tsvector('simple', ...) 入库使用（保留词频）。"""
    # 刻意不去重！
    # 例如：切片里出现 3 次 "延迟" -> 拼出 "... 延迟 ... 延迟 ... 延迟"
    # PostgreSQL 存进 search_tsv 会记成 '延迟':3,7,12，查询时 ts_rank_cd 就能看出“这篇切片重点就在讲延迟”，给它更高分
    return " ".join(tokenize_for_search(text))


def build_or_tsquery(
    query: str,  # 用户在线提问的原始字符串
) -> str:
    """将用户问句转为 PostgreSQL to_tsquery('simple', ...) 可安全执行的 OR 查询串（保序去重 + 截断）。"""
    # 1. 用和入库完全同一套分词规则切词（保证“存进去的词”和“查出来的词”长得一模一样）
    tokens = tokenize_for_search(text=query)

    # 2. 保序去重（类似 JS 的 [...new Set(tokens)]，Python 3.7+ 字典天然按插入顺序保留 key）
    #    为什么查询必须去重？如果问句里出现两次 "延迟"，拼成 "延迟 | 延迟" 会导致 ts_rank_cd 给 "延迟" 重复算分
    unique_tokens = list(dict.fromkeys(tokens))

    # 3. 截断前 MAX_QUERY_TOKENS（32）个词并用 OR (" | ") 拼接
    #    - 为什么用 OR 而不是 AND？用户口语问句常带修饰词（如 "线上"、"请问"），AND 只要切片缺任意 1 个词就直接 0 命中；
    #      用 OR 只要命中任意词就先捞进来，命中越全的切片 ts_rank_cd 分数自然排越前面
    #    - 为什么不怕截断漏掉关键编号？因为第 2 步已经把复合编号排在最前面了
    return " | ".join(unique_tokens[:MAX_QUERY_TOKENS])
```

---

## 4. `search_tsv` 模型增量与 Alembic 迁移

### 模型增量：[app/models.py](../app/models.py)

在 `DocumentChunk` 中新增可空 `TSVECTOR` 列与显式 `GIN` 索引（可空是为了对历史未重建切片保持平滑迁移，不炸掉已有数据）：

```python
# ... 前序模型定义省略，详见 app/models.py ...
class DocumentChunk(Base):
    # ... 前序字段省略 ...
    # “切好后的关键词 + 每个词出现的位置清单”，用来做精确词面匹配
    search_tsv: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        # ... 前序唯一与检查约束省略 ...
        # GIN 倒排索引（词 -> [行号列表]）：普通 B-Tree 只适合单值列排大小，TSVECTOR 多词集合必须显式指定 gin
        Index(
            "ix_document_chunks_search_tsv",
            "search_tsv",
            postgresql_using="gin",
        ),
    )
```

### 迁移脚本：[c93b0e6300e1_add_document_chunks_search_tsv_and_gin_.py](../alembic/versions/c93b0e6300e1_add_document_chunks_search_tsv_and_gin_.py)

```python
def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('document_chunks', sa.Column('search_tsv', postgresql.TSVECTOR(), nullable=True))
    op.create_index('ix_document_chunks_search_tsv', 'document_chunks', ['search_tsv'], unique=False, postgresql_using='gin')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_document_chunks_search_tsv', table_name='document_chunks', postgresql_using='gin')
    op.drop_column('document_chunks', 'search_tsv')
```

> **开发库与测试库双库同步**：生成并审查迁移后，开发库（`memory_v2`）与隔离测试库（`memory_v2_test`）必须同时执行 `alembic upgrade head`，否则离线测试与 Eval 启动检查会直接报错拦截。

---

## 5. RRF 无量纲融合与双路混合检索

### 为什么不能直接把向量分和全文分相加？

- **向量余弦相似度**：范围固定在 `[-1, 1]`，相关切片通常挤在 `0.6 ~ 0.85` 之间。
- **PostgreSQL `ts_rank_cd` 分数**：范围 `[0, +∞)`，受词频和切片长度影响极大，可能从 `0.05` 飙到 `3.5`。

两路分数量纲完全不兼容，直接相加会被数值大的那一路瞬间碾压。

### RRF（Reciprocal Rank Fusion）极小假数据手算

RRF 干脆扔掉原始分数，**只看各路名次（从 1 开始）**，套用极简公式（行业经典平滑常数 `k = 60`）：

$$\text{RRF}(d) = \sum_{i} \frac{1}{k + \text{rank}_i(d)}$$

拿 3 条极小假数据手算一遍：

- 向量路：`[#1 c2 (0.78), #2 c1 (0.74), #3 c3 (0.15)]`
- 全文路：`[#1 c1 (0.80)]`

计算每条切片的 RRF 总分：

- **`c1`（两路全中）**：向量 `#2` + 全文 `#1` = `1/62 + 1/61 = 0.01613 + 0.01639 = 0.03252` → **跃居 `#1`**！
- **`c2`（仅向量命中）**：向量 `#1` = `1/61 = 0.01639` → 落到 `#2`。
- **`c3`（仅向量低位）**：向量 `#3` = `1/63 = 0.01587` → `#3`。

两路都认可的 `c1` 稳稳反超只靠单路冲顶的 `c2`，且完全不需要手工调加权比例。

### 增量源码：[app/services/rag.py](../app/services/rag.py)

入库侧同步把 `lexical_strategy = LEXICAL_STRATEGY_V1` 写进 `compute_document_checksum`，并在 `index_reading_note` 创建/更新切片时写入 `search_tsv=func.to_tsvector("simple", build_tsvector_text(chunks[index]))`。

在线检索侧新增 3 个单职责函数（`search_user_chunks_lexical`、`rrf_fuse`、`search_user_chunks_hybrid`）：

```python
# ... 前序入库与 search_user_chunks 省略，详见 app/services/rag.py ...
DEFAULT_RRF_K = 60  # RRF 排名平滑常数，防止单路第 1 名权重过大碾压双路稳健命中
MIN_HYBRID_CANDIDATE_K = 20  # 混合检索单路最小候选池宽度，保证漏斗上宽下窄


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
    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")
    if rrf_k <= 0:
        raise ValueError("rrf_k 必须大于 0")
    if candidate_k is not None and candidate_k <= 0:
        raise ValueError("candidate_k 必须大于 0")
    if min_score is not None and (min_score < -1.0 or min_score > 1.0):
        raise ValueError("余弦相似度不可能超出 [-1, 1]")

    cleaned_query = query.strip()
    if cleaned_query == "":
        return []

    if candidate_k is None:
        per_branch_limit = max(top_k * 3, MIN_HYBRID_CANDIDATE_K)
    else:
        per_branch_limit = max(candidate_k, top_k)

    # 【关键坑点】min_score 是余弦相似度（通常传 0.3~0.6），只能透传给向量路做前置过滤，
    # 绝不能拿去过滤 RRF 融合后的分数！因为 RRF 就算两路都拿第 1 名，总分最高也只有 1/61 + 1/61 ≈ 0.0328
    vector_candidates = search_user_chunks(
        db,
        user_id,
        cleaned_query,
        top_k=per_branch_limit,
        min_score=min_score,
        model=model,
    )

    lexical_candidates = search_user_chunks_lexical(
        db,
        user_id,
        cleaned_query,
        top_k=per_branch_limit,
    )

    return rrf_fuse(vector_candidates, lexical_candidates, k=rrf_k, top_k=top_k)
```

---

## 6. 实战踩坑记录

### 坑 1：复合编号追加在 `jieba` 词末尾，遇长问句被 32 词截断误砍

**触发条件**：用户粘贴一段超过 32 个去重词元的排查描述，关键工单号 `INC-2026-0814` 恰好写在句子末尾。

```python
# ❌ 先跑 jieba 再追加复合编号：超过 32 词时，排在末尾的 inc20260814 会被 [:32] 一刀切掉
tokens.extend(jieba_tokens)
tokens.extend(compact_codes)

# ✅ 先提取复合编号放到列表最前，再追加 jieba 切出的普通词
tokens.extend(compact_codes)
tokens.extend(jieba_tokens)
```

**底层根因**：`build_or_tsquery` 为了防止长文本拼出上百个 `OR` 拖垮 GIN 索引，必须截断 `unique_tokens[:32]`。将辨识度最高的复合编号排在最前，能确保无论问句多长，精准工单号永远不会被截断。

### 坑 2：`db.rollback()` 后再读取 ORM 属性，悄悄重开只读事务

**触发条件**：自测 `search_user_chunks_lexical` 时，明明在函数末尾调用了 `db.rollback()`，却在断言 `assert not db.in_transaction()` 前顺手读了一次 `note_a1.id`，结果断言直接失败。

```python
# ❌ rollback() 后读 ORM 对象属性，SQLAlchemy 发现对象已过期，悄悄补发 SELECT 重新开启事务
hits = search_user_chunks_lexical(db, user_id, query)
assert hits[0].source_id == note_a1.id
assert not db.in_transaction()  # AssertionError!

# ✅ rollback() 前提前解包为纯 Python 变量，或先断言事务已关闭
note_a1_id = note_a1.id
hits = search_user_chunks_lexical(db, user_id, query)
assert not db.in_transaction()
assert hits[0].source_id == note_a1_id
```

**底层根因**：SQLAlchemy 在 `commit()` / `rollback()` 后默认会 expire 当前 Session 里缓存的 ORM 对象属性；任何后续属性访问都会隐式发一条 `SELECT` 刷新数据并重新开启事务。

### 坑 3：`rrf_fuse` 漏写 `start=1` 与漏掉最终排序

**触发条件**：首版手写 `rrf_fuse` 时直接写了 `enumerate(ranked_list)` 且构造完列表直接返回。

```python
# ❌ 名次从 0 开始（第 1 名错算成 1/60），且字典按插入顺序排列，后进来的两路高分切片没有排到前面
for rank, chunk in enumerate(ranked_list):
    rrf_score_by_chunk_id[chunk.chunk_id] = ... + 1 / (k + rank)
return [replace(chunk_by_id[cid], score=s) for cid, s in rrf_score_by_chunk_id.items()]

# ✅ 显式 start=1，并按 (-score, chunk_id) 确定性重排
for rank, chunk in enumerate(ranked_list, start=1):
    rrf_score_by_chunk_id[chunk.chunk_id] = ... + 1 / (k + rank)
fused_chunks.sort(key=lambda item: (-item.score, item.chunk_id))
```

**底层根因**：Python `dict` 保留的是**首次插入顺序**而非按值大小排序；向量路排 `#1` 的 `c2` 先入字典，哪怕两路全中的 `c1` 后来总分更高，不显式 `.sort()` 它依然排在 `c2` 后面。

### 坑 4：拿 `min_score` 去过滤 RRF 融合后的分数，导致命中全军覆没

**触发条件**：调用方传入向量相似度门槛 `min_score = 0.4`。

```python
# ❌ 用余弦门槛过滤 RRF 输出：两路都第 1 名最高也才 1/61 + 1/61 ≈ 0.0328，全部被过滤成 []
fused = [c for c in rrf_fuse(vec, lex) if c.score >= min_score]

# ✅ min_score 只传给向量路，绝不碰 RRF 融合结果
vector_candidates = search_user_chunks(..., min_score=min_score)
```

**底层根因**：`min_score` 是余弦相似度尺度（`[-1, 1]`），而 RRF 倒数排名总分天生在 `0.01 ~ 0.033` 极小区间内，两者绝不可混用。

---

## 7. 设计权衡

### 为什么选“Python `jieba` + PG 原生 `TSVECTOR`”，而不装外部 BM25 插件或换 Elasticsearch？

本地标准 `pgvector/pgvector:pg17` 容器默认不含 `zhparser` / `pg_search`。在 Python 侧用轻量 `jieba` 预处理后写入 PG 原生 `TSVECTOR` + `GIN`，**零新中间件、零自定义 Docker 镜像构建、与现有 `documents` / `document_chunks` 共享强事务与行级权限隔离**，单库即可完整跑通混合检索。

### 为什么混合检索单路候选池必须放大到 `max(top_k * 3, 20)`？

检索链路是**上宽下窄的漏斗**。如果最终只要 `top_k = 5`，而向量路与全文路各自也只捞 5 条，那排在向量第 7 名的精确工单切片根本进不了 RRF 复试池，失去两路互补的意义。

---

## 8. 30 秒速查 Q&A

### Q1：为什么入库分词不去重，而查询分词必须保序去重？

入库保留词频，能让 PostgreSQL 的 `ts_rank_cd` 看出“某关键词在切片中反复出现”并给更高权重；查询去重是为了避免 `"延迟 | 延迟"` 重复计分，同时防止冗余词占满 32 词保护上限。

### Q2：`search_tsv` 上为什么不能建默认 B-Tree 索引？

B-Tree 依赖单值大小比较做分层查找，而 `search_tsv` 每一行存的是包含几十上百个词元的集合；多值列必须用 `GIN` 倒排索引（`词 -> [行号列表]`）才能实现秒级命中。

### Q3：`rrf_fuse` 里为什么看起来只有一层对 `ranked_list` 的循环，却能算出两路总分？

因为总账本字典 `rrf_score_by_chunk_id` 定义在循环外面。外层 `for ranked_list in ranked_lists` 扫第 1 路时写入向量分，扫第 2 路时遇到同一个 `chunk_id` 就通过 `.get(cid, 0.0) + 1/(k+rank)` 累加到同一格里。

### Q4：为什么全文路不用传 `min_score`，而向量路需要？

向量检索无论多不相关都会算出一个余弦距离，需要 `min_score` 挡掉毫不相干的弱匹配；全文路本身靠 `search_tsv @@ tsquery` 精确命中词元，一个词都没命中的切片直接被 SQL 过滤掉了。
