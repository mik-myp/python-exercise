# Memory v2 · 25：`reading_notes` 建模与保数据增量迁移

最近更新：2026-12-03

前 24 篇搭完了 Memory v2 的首期 5 张核心表与 15 个接口。从这一步开始，我们正式演进**已有数据的真实数据库**：从零设计第 6 张表 `reading_notes`（长篇读书笔记，为 Stage 3 RAG 准备真实长文本语料），并通过一次保数据的 Alembic 增量迁移把开发库和测试库同步升到新版本。

---

## 1. 从 4 句需求反推 `reading_notes` 表结构

拿到一段大白话需求时，先不急着写 ORM，先按“实体 → 关系与删除联动 → 约束取舍”定好表蓝图：

1. **归属与内容**：登录用户可以写多篇长篇读书笔记，每篇有短标题（`String(200)`）和长篇 Markdown 正文（`Text`）。
2. **可选关联书架**：笔记可以关联自己的一条 `bookshelf_entries` 记录，也可以不关联任何书（独立阅读思考）。
3. **删除联动**：删除一条书架记录时，**不能顺带删掉用户辛苦写的长篇笔记**，只把关联解绑。
4. **时间与非空**：沿用 `BookshelfEntry` 的 `created_at` / `updated_at` 风格，并用 `CHECK` 拒绝空标题和空正文。

### 三个容易纠结的设计判断

- **主键与外键类型**：Memory v2 全项目主键都是 `String(36)` UUID。外键类型必须与被引用主键完全一致，因此 `id`、`user_id`、`entry_id` 全部采用 `String(36)`，而不是 SQLite 练习里常用的整数 `INTEGER`。
- **`(user_id, entry_id)` 不加 `UNIQUE`**：同一本书完全可以写多篇不同章节的读书笔记。
- **`(user_id, title)` 也不加 `UNIQUE`**：标签（`tags`）是分类名，同人重名没意义；笔记是内容实体，读不同书时随手都起名《第 1 章读后感》或《精彩摘录》很常见，靠主键 `id` 区分即可，不必用唯一约束卡死用户体验。

---

## 2. 外键删除策略 `ondelete` 一眼对照

当父表某一行被删除时，数据库如何处理子表里指向它的外键行？日常后端开发核心就是这 3 种策略：

| 策略 | 删父表时数据库的行为 | Memory v2 中的对应场景 |
|---|---|---|
| **`RESTRICT` / 默认不写** | 子表还有引用就**直接报错拒绝删除** | `bookshelf_entries.book_id`（还有人在读就不让删共享书目） |
| **`CASCADE`** | 删父表时**顺带删掉子表关联行** | `entry_tags`（删书架记录或删标签时自动清理中间表） |
| **`SET NULL`** | **保留子表行**，只把外键列自动改回 `NULL` | `reading_notes.entry_id`（删书架记录时保留笔记，只解绑关联） |

原生 SQL 与 SQLAlchemy 写法一一对应：

```sql
-- 原生 PostgreSQL 建表约束
FOREIGN KEY ("entry_id") REFERENCES "bookshelf_entries" ("id") ON DELETE SET NULL
```

```python
# SQLAlchemy 2.x 对应写法
entry_id: Mapped[str | None] = mapped_column(
    String(36),
    ForeignKey("bookshelf_entries.id", ondelete="SET NULL"),
)
```

> **前提条件**：只有**允许为 `NULL`** 的外键列，才能配 `ondelete="SET NULL"`，否则删除父表记录触发置空时会撞上 `NOT NULL` 约束报错。

---

## 3. 新增 `ReadingNote` 模型与增量迁移脚本

### ORM 模型（[app/models.py](../app/models.py)）

```python
class ReadingNote(Base):
    """长篇读书笔记表：归属用户，可选关联书架记录。"""

    __tablename__ = "reading_notes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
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
```

### 生成并审阅增量迁移脚本

模型写好后，先生成增量迁移脚本并人工核对内容，确认无误再执行 `upgrade`：

```bash
uv run alembic revision --autogenerate -m "add reading_notes table"
```

生成的 [b199249b3480_add_reading_notes_table.py](../alembic/versions/b199249b3480_add_reading_notes_table.py) 核心部分如下：

```python
revision: str = "b199249b3480"
down_revision: Union[str, Sequence[str], None] = "9dfa25c224fa"


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "reading_notes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("entry_id", sa.String(length=36)),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "char_length(content) >= 1",
            name=op.f("ck_reading_notes_content_not_empty"),
        ),
        sa.CheckConstraint(
            "char_length(title) >= 1",
            name=op.f("ck_reading_notes_title_not_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["entry_id"],
            ["bookshelf_entries.id"],
            name=op.f("fk_reading_notes_entry_id_bookshelf_entries"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_reading_notes_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reading_notes")),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("reading_notes")
```

> **小知识：省略 `nullable` 时的默认规则**
> - 在 SQLAlchemy 2.x 里，`Mapped[str | None]` 省略 `nullable` 会自动推导为 `nullable=True`；不带 `| None` 的 `Mapped[str]` 省略时则推导为 `nullable=False`。
> - 在 Alembic 的 `sa.Column(...)` 里没有类型标注参与推导，省略 `nullable` 一律默认为 `nullable=True`。

---

## 4. 保数据双库增量升级与验证

首版迁移是 `9dfa25c224fa`，本次增量脚本的 `down_revision` 自动指向它，形成版本链：

```text
9dfa25c224fa (init core tables) ──▶ b199249b3480 (add reading_notes table) [head]
```

### 升级开发库与检查零漂移

```bash
cd fastapi-exercise/backend/memory-sqlalchemy

# 1. 升级开发库到最新版本（保留原有表和数据，只增量执行新增迁移）
uv run alembic upgrade head

# 2. 确认当前版本号已推进到新 head
uv run alembic current

# 3. 检查 ORM 模型与真实数据库表结构是否完全一致
uv run alembic check
```

正常输出：
- `alembic current`：`b199249b3480 (head)`
- `alembic check`：`No new upgrade operations detected.`

### 同步升级测试库并跑通回归

测试库沿用[笔记 19](19-为测试库应用现有Alembic迁移.md)的做法，只在单条命令里临时覆盖 `DATABASE_URL`，不修改 `.env`：

```bash
set -a && source .env && set +a
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic upgrade head
DATABASE_URL="$TEST_DATABASE_URL" uv run alembic current

# 验证原有 112 项业务回归未受任何破坏
uv run pytest -q
```

### 直查数据库核对最终落地结构

在 PostgreSQL 开发库与测试库分别执行 `\d reading_notes`，确认最终建表结果完全符合预期：

- `entry_id` 的 `Nullable` 为空（允许 `NULL`）；
- 主键 `"pk_reading_notes"`、非空检查 `"ck_reading_notes_title_not_empty"` / `"ck_reading_notes_content_not_empty"` 均已按统一命名约定生效；
- 外键 `"fk_reading_notes_entry_id_bookshelf_entries"` 明确带上了 `ON DELETE SET NULL`；
- 开发库里原本已有的 2 条 `users` 记录完整保留，没有因为新增表而丢失任何旧数据；原有 `112 passed` 回归测试全绿。
