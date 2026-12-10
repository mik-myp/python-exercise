# Memory v2 · 50：`documents` 与 `document_chunks` 建模及 `pgvector` 增量迁移

最近更新：2026-12-10

前面在 [笔记 48](48-RAG基础原理：切块、Embedding与相似度度量.md) 和 [笔记 49](49-最小Embedding语义检索与固定窗口切块实验.md) 里，我们已经在内存里跑通了切块和 `bge-m3` 批量向量化。现在要把读书笔记的切片与向量正式落进 PostgreSQL，这一步先搭好底层存储：`documents` 与 `document_chunks` 两张表，以及让数据库原生支持 1024 维向量的 `pgvector` 增量迁移。

---

## 1. 为什么不能把向量塞进 `reading_notes`，而要拆成两张表？

拿 1 篇极小假数据就能看清数据关系：用户小王写了 1 篇 1200 字的读书笔记（`reading_notes.id = "note-1"`），按固定窗口会被切成 **3 个块**（chunk 0 / 1 / 2），每个块各自算出 1 条 1024 维向量。

1 篇笔记对应 **N 个切片与向量（一对多）**，显然不可能塞回 `reading_notes` 的单行里，所以必须拆出子表 `document_chunks`。

那为什么不让 `document_chunks` 直接挂一个 `note_id`，还要在中间多建一张父表 `documents`？有两个工程原因：

1. **统一多来源入口**：今天知识库语料只来自 `reading_notes`，未来还会导入本地 Markdown 或 PDF 书摘（它们不在 `reading_notes` 表里）。有了 `documents` 作为统一“知识库目录表”，所有来源都能统一登记为一条文档。
2. **集中管理整篇级别状态**：这篇文档的标题快照、内容指纹（`content_checksum`）、当前对外生效的切片版本号（`active_version`）都属于整篇文档的公共元数据，放在父表 1 行里维护最干净，不必在几十个切片里重复冗余。

---

## 2. 三个关键表设计取舍

### 多态来源 `source_type + source_id`（不加外键指向 `reading_notes`）

因为 `documents` 要兼容多种语料来源，外键只能固定指向某一张表，无法同时指向 `reading_notes` 和未来的文件上传表。这里采用多态来源组合，类似 TypeScript 里的判别联合类型：

```ts
type DocSource = { sourceType: "reading_note"; sourceId: string };
```

同时加 `UniqueConstraint("user_id", "source_type", "source_id")`，保证同一用户的同一来源文档在知识库里最多只有 1 条主档案。

> **重要副作用**：因为 `source_id` 没有外键指向 `reading_notes.id`，删除一篇读书笔记时数据库**不会**自动级联删除 `documents`，必须在删笔记接口的同一事务里手动删除对应 `Document`（详见 [笔记 51](51-内容指纹、版本原子切换与笔记向量化入库闭环.md)），否则检索时会搜出已删除笔记的“幽灵切片”。

### `document_chunks` 刻意冗余一份 `user_id`

虽然父表 `documents` 上已经有 `user_id`，但在线向量检索时，PostgreSQL 需要直接扫描 `document_chunks` 算相似度。

在子表直接冗余 `user_id` 后，检索 SQL 可以直接在单表下推 `WHERE user_id = :uid` 完成权限硬隔离，既守住不跨用户泄漏数据的底线，也免去了每次算相似度前都必须先连表才能过滤归属人。

### 不设“空壳草稿状态”：`active_version >= 1` 且 `content_checksum` 非空

我们把耗时的切块和外部 Embedding API 调用全部放在数据库事务之外，**只有整篇笔记的全部向量都算成功，才开短事务写入 `documents` 与 `document_chunks`**。

因此数据库里永远不会出现“建了文档头行但 0 个切片”的半成品状态：`active_version` 直接约束 `>= 1`，`content_checksum` 直接约束非空且固定 64 位（SHA-256 十六进制长度）。

### 外键删除策略

`document_chunks.document_id` 指向 `documents.id` 设 `ondelete="CASCADE"`。文档头记录一旦删除，名下切片立刻连根清除，不留孤儿数据。

---

## 3. PostgreSQL `pgvector` 与 SQLAlchemy 模型

原生 PostgreSQL 只认识标量类型（`text`、`integer` 等），不认识 1024 维浮点数向量。本地 Docker 镜像 `pgvector/pgvector:pg17` 已内置 `vector` 扩展，开启后数据库就多出原生列类型 `vector(1024)` 以及向量距离运算符。

Python 侧先安装官方适配器包：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv add pgvector
```

安装后即可在 SQLAlchemy 模型中导入 `from pgvector.sqlalchemy import Vector`，像 `String(200)` 一样声明 `Vector(1024)` 列。

在 [app/models.py](../app/models.py) 末尾增量新增的两张模型（前 9 张老表略）：

```python
# ... 前序导入略
from pgvector.sqlalchemy import Vector

# ... User ~ LlmCallLog 略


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
    )
```

---

## 4. 生成与执行双库保数据迁移

生成增量迁移脚本（先不升级，必须人工审查）：

```bash
uv run alembic revision --autogenerate -m "add documents and document_chunks"
```

审查并修完下方两个真坑后，依次对开发库 `memory_v2` 和隔离测试库 `memory_v2_test` 执行升级（完整迁移脚本见 [8f58c7bc4038_add_documents_and_document_chunks.py](../alembic/versions/8f58c7bc4038_add_documents_and_document_chunks.py)）：

```bash
# 1. 升级开发库
uv run alembic upgrade head

# 2. 用独立进程临时覆盖 DATABASE_URL，升级测试库
DATABASE_URL="postgresql+psycopg://memory_v2_app:memory_v2_dev_password@127.0.0.1:5433/memory_v2_test" uv run alembic upgrade head
```

升级后在 PostgreSQL 里用 `\d document_chunks` 可看到 `embedding` 列已经落成原生类型 `vector(1024)`，且外键 `fk_document_chunks_document_id_documents` 带有 `ON DELETE CASCADE`。

---

## 5. 实战踩坑详析

### 坑 1：Alembic `--autogenerate` 漏导 `pgvector.sqlalchemy`，只补 `import pgvector` 也有隐患

**触发条件与现象**：
执行 `--autogenerate` 后，Alembic 会在 `upgrade()` 里生成 `pgvector.sqlalchemy.vector.VECTOR(dim=1024)`，但文件顶部**不会**自动补 `import`。直接跑 `alembic upgrade head` 会立刻报 `NameError: name 'pgvector' is not defined`。

即便手动补了一句 `import pgvector`，单独导入这个迁移脚本或跑离线 SQL 生成（`alembic upgrade head --sql`）时依然可能报 `AttributeError: module 'pgvector' has no attribute 'sqlalchemy'`。

```python
# ❌ 1. Alembic 自动生成时完全漏导，直接 NameError
from alembic import op
import sqlalchemy as sa

# ❌ 2. 只导顶层包：pgvector/__init__.py 默认不导入 sqlalchemy 子模块
import pgvector

# ✅ 显式导入子模块，脚本完全自洽
import pgvector.sqlalchemy
```

**底层根因**：
Python 导入顶层包（`import pgvector`）时，只会执行 `pgvector/__init__.py`，不会自动挂载所有子模块（实测 `hasattr(pgvector, "sqlalchemy")` 为 `False`）。在线迁移有时会因为 `env.py` 顺带导入了 `app.models` 而侥幸没报错，但一旦脱离 `env.py` 或走离线模式就会当场翻车。

### 坑 2：`op.execute("CREATE EXTENSION IF NOT EXISTS vector")` 写到了模块顶层

**触发条件与现象**：
为了保证迁移脚本在全新空数据库上也能自动启用 `vector` 扩展，手动加了 `op.execute(...)`，但放到了 `def upgrade()` 外面的模块顶层：

```python
# ❌ 写在函数外：Alembic 仅扫描版本树 import 文件时就会直接执行并崩溃
op.execute("CREATE EXTENSION IF NOT EXISTS vector")

def upgrade() -> None:
    op.create_table('documents', ...)
```

```python
# ✅ 缩进放进 upgrade() 函数体最开头、建表之前
def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('documents', ...)
```

**底层根因**：
Alembic 在运行 `history`、`current` 或 `upgrade` 建立迁移版本图时，会先 `import` 全部迁移文件。模块顶层代码在 `import` 瞬间就会执行，而此时 Alembic 还没有绑定数据库连接上下文（`MigrationContext`），直接调 `op.execute(...)` 会报错。所有 DDL 操作必须写在 `upgrade()` / `downgrade()` 函数体内部。

---

## 6. 30 秒速查 Q&A

### Q1：为什么 `documents` 存 `source_type + source_id`，而不直接设 `ForeignKey("reading_notes.id")`？

外键只能指向固定单表；多态来源让同一张知识库目录表未来能无缝接 Markdown、PDF 等多种文件。代价是删除源笔记时必须在业务代码同事务里手动删 `Document`，不能依赖数据库外键级联。

### Q2：`documents` 已经有 `user_id` 了，为什么 `document_chunks` 还要再存一份？

在线向量检索直接扫描 `document_chunks` 算相似度，子表冗余 `user_id` 能让 `WHERE user_id = :uid` 直接下推到单表 SQL 过滤，既守住跨用户隔离底线，又省去大表连表过滤的开销。

### Q3：为什么把 `embedding_model` 存在 `document_chunks` 里，还要要求 `Vector(1024)` 锁死维度？

不同 Embedding 模型即便维度同为 1024，语义坐标系也完全不互通，混算相似度毫无意义；显式记录 `embedding_model` 能防止跨模型混搜，并在换模型时精准识别哪些旧切片需要重建。

### Q4：Alembic 遇到 `pgvector` 列类型时，哪两件事必须人工检查？

一是顶部必须补齐 `import pgvector.sqlalchemy`（不能只写 `import pgvector`）；二是在 `upgrade()` 函数体开头补上幂等的 `op.execute("CREATE EXTENSION IF NOT EXISTS vector")`，确保脚本迁移到新空库也能顺利建表。
