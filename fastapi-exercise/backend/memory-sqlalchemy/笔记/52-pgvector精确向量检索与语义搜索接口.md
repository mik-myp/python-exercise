# Memory v2 · 52：`pgvector` 精确向量检索与语义搜索接口

最近更新：2026-12-10

笔记向量化入库之后，在线检索并不是“拿问题算个向量 → 全表按余弦距离取前 `top_k` → Python 里筛一下自己的记录”这么简单。一旦多用户共存、文档发生过版本更新或切换过 Embedding 模型，错误的分层过滤会让真正相关的切片被挤出前 `top_k`，甚至造成严重的跨用户越权泄密。

本篇把 RAG 在线检索底座落地到 [app/services/rag.py](../app/services/rag.py)、[app/schemas.py](../app/schemas.py) 与 [app/routers/rag.py](../app/routers/rag.py)，先独立打通纯语义搜索接口 `POST /api/v2/rag/search`。

---

## 1. 为什么过滤必须下推到 SQL 层？（4 条假数据推演）

假设用户 **Alice (`u1`)** 提问「怎么防 SQL 注入」，将问题向量化后得到简化的 2 维向量 `[1, 0]`，要求返回最相关的 **`top_k = 2`** 条切片。此时库里 `document_chunks` 关联 `documents` 有 4 条记录：

| 切片 | 归属用户 | `version` vs `active_version` | `embedding_model` | 余弦距离（越小越近） |
|---|---|---|---|---|
| `chunk_A` | Bob (`u2`) | `1 == 1` | `bge-m3` | `0.00` |
| `chunk_B` | Alice (`u1`) | `1 != 2`（旧版残留） | `bge-m3` | `0.02` |
| `chunk_C` | Alice (`u1`) | `2 == 2` | `old-model` | `0.05` |
| `chunk_D` | Alice (`u1`) | `2 == 2` | `bge-m3` | `0.20` |

### 反面写法：全表 `LIMIT 2` 后在 Python 里 `if` 过滤

数据库先按余弦距离捞出最近的 2 条：`chunk_A`（Bob 的）和 `chunk_B`（Alice 的旧版）。Python 拿到后一过滤，两条全被踢掉，最终返回 **0 条**！

明明库里躺着完全合规的 `chunk_D`，却被非法数据硬生生挤出了前 `top_k`；而且只要少写一个 `if`，Bob 的私密笔记就直接泄漏给 Alice。

> **前端类比**：这就像后端接口不按条件过滤就直接 `slice(0, 10)` 返回第一页，前端再对这 10 条做 `filter(item => item.isMine)`，结果当前页空了，明明第 11 条才是你的数据。

### 正确写法：SQL `WHERE` 三道闸门先拦干净，再排序截断

1. **先算问题向量（零数据库事务）**：直接把清理后的 `query` 拿去调 `embed_texts([cleaned_query])`，此时不占任何数据库连接。
2. **`JOIN Document` + `WHERE` 三道闸门**：
   - `DocumentChunk.user_id == user_id` 且 `Document.user_id == user_id`（双重归属隔离，绝不碰他人切片）
   - `DocumentChunk.version == Document.active_version`（只认当前生效版本，绝不混出旧块）
   - `DocumentChunk.embedding_model == target_model`（锁死同一向量坐标系，防止跨模型乱算夹角）
3. **计算余弦距离 + 确定性排序 + `LIMIT top_k`**：
   - 经三道闸门后只剩 `[chunk_D]`，按 `distance_expr ASC, DocumentChunk.id ASC` 排序（主键 `id` 做决胜局，防止余弦距离完全相等时返回顺序抖动）。
   - 返回给业务层时换算成直觉分数：`score = 1.0 - float(distance)`（范围 `-1 ~ 1`，越大越像）。

---

## 2. 两个容易误解的底层直觉

### `distance_expr` 写在 `where(...)` 前面，会先算全表距离吗？

**不会！** Python 从上到下的代码顺序容易给人一种“先算了全表再过滤”的错觉，实际这里有两层机制：

1. **Python 侧只是拼一块 SQL 公式积木**：`DocumentChunk.embedding` 是 ORM 列定义，调用 `.cosine_distance(query_vector)` 既不发网络请求也不遍历表，只是在内存里构造了代表 PostgreSQL `document_chunks.embedding <=> :param` 的表达式对象（类似 JS 先拼好模板字符串，存成变量方便在 `select(...)` 和 `order_by(...)` 里复用）。
2. **PostgreSQL 侧永远先 `WHERE` 再算距离**：`db.execute(...)` 把整条 SQL 发过去后，数据库按 `FROM / JOIN` → `WHERE`（筛出当前用户、同模型、生效版本）→ 只对合法候选行计算 `<=>` → `ORDER BY` → `LIMIT` 的顺序执行。

### `min_score` 门槛：单调性巧合与 SQL 下推收益

假设合法候选的距离排完序是 `[0.1, 0.3, 0.7, 0.9]`，要求 `top_k = 3` 且 `min_score = 0.5`（等价于 `distance <= 0.5`）：

- **SQL 层 `WHERE distance <= 0.5` 再 `LIMIT 3`**：`[0.1, 0.3]`；
- **先 `LIMIT 3` 再 Python 过滤**：先取 `[0.1, 0.3, 0.7]` 再踢掉 `0.7`，结果也是 `[0.1, 0.3]`。

这是因为门槛和排序依据的是**同一个单调量 `distance`**，不合格的都在队尾，挤不掉前面（这和 `user_id` 等非距离条件完全不同）。但工程上仍然把 `distance_expr <= 1.0 - min_score` 写在 SQL 层 `WHERE` 里，直接省掉把低分无关切片的大段 `content` 从数据库传回 Python 内存的网络序列化开销。

---

## 3. 核心增量代码（与源码逐行对齐）

### 3.1 精确向量检索服务：[app/services/rag.py](../app/services/rag.py)

在已有入库服务之上，新增常量 `DEFAULT_TOP_K`、与 ORM 脱钩的纯数据结构体 `RetrievedChunk` 及 `search_user_chunks`：

```python
# ... 前序导入与入库常量略

DEFAULT_TOP_K = 5  # 默认检索后返回 top_k 条（兼顾召回覆盖面与下游 LLM 上下文预算）


# ... IndexNoteResult 略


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


# ... compute_document_checksum / split_text / embed_texts / index_reading_note 略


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
```

### 3.2 检索 Schema 与纯只读接口：[app/schemas.py](../app/schemas.py) & [app/routers/rag.py](../app/routers/rag.py)

在 [app/schemas.py](../app/schemas.py) 新增检索请求与公开响应（隐藏 `user_id`）：

```python
# ... 前序 Schema 略


class RagSearchRequest(ForbidBaseModel):
    """纯语义检索请求体：校验提问、返回条数上限与可选相似度门槛。"""

    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    # strict=True 禁止 true/"5" 混入，同时限制上限 20 防恶意拖垮查询
    top_k: Annotated[int, Field(default=5, ge=1, le=20, strict=True)]
    # 不加 strict=True：允许前端传整数 0 或 1 自动转为浮点
    min_score: Annotated[float, Field(ge=-1.0, le=1.0)] | None = None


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
```

新建 [app/routers/rag.py](../app/routers/rag.py) 并挂载到 [app/main.py](../app/main.py)（`app.include_router(rag.router)`）：

```python
@router.post(
    "/rag/search",
    status_code=status.HTTP_200_OK,
    response_model=RagSearchPublic,
)
def rag_search(
    query: Annotated[NoQuery, Query()],
    data: Annotated[RagSearchRequest, Body()],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """纯只读语义检索：将用户问题向量化并按 SQL 强隔离下推召回 Top-K 切片（不调聊天 LLM）。"""
    # 提前解包 user_id 并结束 get_current_user 留下的只读事务，避免等待外部 Embedding API 时连接挂成 idle in transaction
    user_id = current_user.id

    db.rollback()

    # ValueError（参数或模型维度不合法）映射 422；APIError/RuntimeError（上游网关故障或 .env 漏配）映射 502，异常先 rollback 清理事务
    try:
        user_chunks = search_user_chunks(
            db=db,
            user_id=user_id,
            query=data.query,
            top_k=data.top_k,
            min_score=data.min_score,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    except (APIError, RuntimeError):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="上游 Embedding 网关故障或缺少配置",
        )
    return {"query": data.query, "items": user_chunks}
```

### 3.3 真实运行现象（`bge-m3` 分数对照）

对 Alice 入库《PostgreSQL 事务隔离笔记》与《番茄炒蛋家常做法》，同时对 Bob 入库字面极近的《数据库防脏读绝密秘籍》，Alice 提问「数据库怎么防止读到未提交的脏数据」：

- **无门槛（`top_k=2, min_score=None`）**：返回 2 条，Bob 的笔记 **0 泄漏**；第 1 名《PostgreSQL 事务隔离笔记》`score = 0.6456`，第 2 名《番茄炒蛋》`score = 0.2458` 也被硬凑进结果。
- **加门槛（`min_score=0.4`）**：`0.2458` 的《番茄炒蛋》在 SQL 层直接拦掉，仅剩 1 条高相关切片；设 `min_score=0.95` 时返回 `[]`。

---

## 4. 实战踩坑详析

### 坑 1：SQLAlchemy `stmt.where(...)` 没接住返回值，`min_score` 静默失效

**触发条件与现象**：
给 `search_user_chunks` 追加可选 `min_score` 门槛时，把追加条件直接写成了独立的调用语句，没有语法报错，运行时也不崩，但门槛过滤完全不生效。

```python
# ❌ Select 对象不可变：.where(...) 返回新对象，原 stmt 纹丝不动，门槛被静默丢弃
if min_score is not None:
    stmt.where(distance_expr <= 1.0 - min_score)

# ✅ 必须用 stmt = 接住返回的新 Select 对象（类比 JS arr = arr.filter(...)）
if min_score is not None:
    stmt = stmt.where(distance_expr <= 1.0 - min_score)
```

**底层根因**：
SQLAlchemy 2.x 的 `Select` 查询构造器采用不可变（generative）链式设计，`.where()` / `.order_by()` / `.limit()` 都不会原地修改原对象，而是返回一个附带新子句的克隆对象。

### 坑 2：`top_k <= 0` 静默返回 `[]`，悄悄掩盖调用方 Bug

**触发条件与现象**：
初版参数校验写成 `if top_k <= 0: return []`。当上层调用误传 `top_k=0` 或负数时，系统不会报错，而是静默返回空列表，上层会误以为“用户知识库里没有相关笔记”。

```python
# ❌ 静默吞掉非法参数，把程序 Bug 伪装成“无检索命中”
if top_k <= 0:
    return []

# ✅ 非法参数直接抛 ValueError，纯空白查询才安静早退返回 []
if top_k <= 0:
    raise ValueError("top_k 必须大于 0")
```

**底层根因**：
“参数不合法”属于契约违背，应快速失败暴露问题；“用户什么有效字都没输”属于合法空输入，早退返回 `[]` 即可。

### 坑 3：清理完 `cleaned_query` 却把原版 `query` 传给了 `embed_texts`

**触发条件与现象**：
先写了 `cleaned_query = query.strip()` 并做了空判断，下一行却顺手写了 `embed_texts([query], ...)`，导致带首尾多余空格或换行的原始字符串被发给 Embedding 模型。

```python
# ❌ 校验用了 cleaned_query，发给模型却传了未清理的原 query
cleaned_query = query.strip()
if not cleaned_query:
    return []
query_vector = embed_texts([query], model=target_model)[0]

# ✅ 全程统一传递 cleaned_query
query_vector = embed_texts([cleaned_query], model=target_model)[0]
```

### 坑 4：忽略 `get_current_user` 遗留的只读事务，等 Embedding API 时挂起连接

**触发条件与现象**：
`search_user_chunks` 内部刻意把 `embed_texts` 放在查库之前，但放到路由 `rag_search` 里时容易忘掉：FastAPI 在进入路由函数前先执行了 `Depends(get_current_user)`，里面的 `db.get(User, ...)` 已经在 `db` 上开启了只读事务。

```python
# ❌ 没结束鉴权留下的只读事务，等待外部 Embedding API 期间连接一直处于 idle in transaction
user_id = current_user.id
user_chunks = search_user_chunks(db=db, user_id=user_id, query=data.query, ...)

# ✅ 解包 user_id 后立刻 db.rollback() 结束只读事务，再调外部 Embedding
user_id = current_user.id
db.rollback()
user_chunks = search_user_chunks(db=db, user_id=user_id, query=data.query, ...)
```

**底层根因**：
任何依赖项在路由执行前触碰了 `db`，都会留下隐式事务；跨网络调外部 AI 接口前必须养成“解包纯变量 → `db.rollback()`”的条件反射。

---

## 5. 设计权衡

### 为什么要单独暴露纯检索接口 `POST /api/v2/rag/search`，不一步到位只做问答？

排错与评估解耦：把“检索有没有找准（Recall）”和“LLM 有没有答好（Faithfulness）”彻底分开。有了独立检索接口，能第一时间观察真实切片的 `score` 分布、排查召回漏掉的原因，后续做离线评估也能直接评测检索层。

### 为什么语义搜索用 `POST` 而不是 `GET`？

用户的自然语言检索问题可能是几百字的长段落，放进 JSON Body 不受 URL 长度限制，也避免把用户的私密提问明文刷进反向代理的访问日志。

---

## 6. 30 秒速查 Q&A

### Q1：为什么 `user_id`、`version == active_version`、`embedding_model` 必须在 SQL 层过滤？

因为这三个条件和余弦距离无关，非法切片可能距离 `0.00` 排在最前面；若先全表 `LIMIT top_k` 再在 Python 过滤，合法切片会被非法切片挤出前 `top_k`，且稍有疏忽就会发生跨用户泄密。

### Q2：`distance_expr` 写在 `where` 之前，会先计算全表向量距离吗？

不会。Python 侧只是构造了一个 SQL 表达式积木；真正发到 PostgreSQL 执行时，数据库永远先跑 `FROM / JOIN` 和 `WHERE` 筛出当前用户的合法切片，再对这些行算 `<=>` 距离。

### Q3：`score >= min_score` 怎么换算成 `pgvector` 的余弦距离条件？

`pgvector` 余弦距离 `distance = 1.0 - score`，因此 `score >= min_score` 等价于 `distance_expr <= 1.0 - min_score`，可直接写成 `stmt = stmt.where(distance_expr <= 1.0 - min_score)`。

### Q4：为什么 `ORDER BY distance_expr ASC` 后还要加 `DocumentChunk.id ASC`？

防同分抖动（确定性排序）：两条切片与提问的余弦距离完全相等时，PostgreSQL 不保证返回顺序稳定，补主键作次级排序可确保相同输入每次顺序 100% 一致。
