# Memory v2 · 33：`chat_sessions` 与 `chat_messages` 最小建模与增量迁移

最近更新：2026-12-04

前几步的对话历史全存在脚本内存列表 `messages` 里，关掉终端就丢。现在正式进入 Memory v2 数据库后端，把多轮对话持久化下来。

按“先做最小实现、用到什么再补什么”的节奏，这一步先只建聊天最核心的 **2 张表**：

- `chat_sessions`：记录用户创建的聊天会话（类似左边栏的对话列表）；
- `chat_messages`：记录某个会话里按顺序排列的对话消息。

调用日志表（`llm_call_logs`）和额外复合索引先不提前堆砌，等最小聊天接口跑通、真的遇到记账与统计需求时再按需增量迁移。

---

## 1. 表设计的 3 个关键取舍

### 1. 为什么不能只靠 `created_at` 给聊天记录排序？

在 PostgreSQL 里，`func.now()`（对应 SQL 的 `now()`）返回的不是“执行 `INSERT` 那一微秒的时间”，而是**当前事务开始时的时间**。

如果后端在同一个事务里先后插入一条 `user` 消息和一条 `assistant` 消息，两行的 `created_at` 会**一模一样**。只按时间排序时数据库不保证谁在前谁在后，刷新页面就可能出现“AI 回复跑到提问前面”的错位。

因为全库主键统一使用随机 UUID（不能比大小），最稳妥的解法是给 `chat_messages` 增加一个会话内递增序号 `seq`（从 1 开始），再配合 `UniqueConstraint("session_id", "seq")` 防止撞号，查询时固定按 `seq ASC` 排序。

### 2. 删会话时，里面的消息怎么处理？

和 Stage 1 用过的两种外键删除策略一致：

- `entry_tags`（关联关系）跟着书架删除一起清 → `ondelete="CASCADE"`；
- `reading_notes`（用户长篇笔记）不能跟着书架蒸发 → `ondelete="SET NULL"`。

聊天窗口删除时，里面的消息属于该会话的附属记录，因此 `chat_messages.session_id` 外键设为 `ondelete="CASCADE"`，删会话自动级联清空消息，不留孤儿行。

### 3. 最小数据库兜底约束

- `chat_sessions.title`：默认 `"新对话"`（`server_default="新对话"`），加 `char_length(title) >= 1` 防空串；
- `chat_messages.seq`：`seq >= 1`；
- `chat_messages.content`：`Text` 类型，加 `char_length(content) >= 1` 防空消息；
- `chat_messages.role`：`role IN ('system', 'user', 'assistant', 'tool')`（顺手预留 `'tool'`，后续做 Tool Calling 时不用专门改约束）。

---

## 2. ORM 模型代码（[app/models.py](../app/models.py)）

```python
class ChatSession(Base):
    """聊天会话表：归属单个用户，保存会话标题与活跃时间。"""

    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    # server_default="新对话" 由数据库兜底（但 Python 显式传 title=None 时不会触发，路由层仍需回退）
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
    # ondelete="CASCADE"：删除聊天会话时由数据库级联清空其下全部消息，不留孤儿行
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
```

---

## 3. 生成、审阅与双库保数据升级

先确认本地 PostgreSQL 容器已经启动（`docker compose up -d` 并用 `docker compose ps` 看状态为 `Up (healthy)`），再生成增量迁移：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv run alembic revision --autogenerate -m "add chat sessions and messages tables"
```

本次生成的迁移版本是 `b199249b3480 → 7b411c337dff`（[7b411c337dff_add_chat_sessions_and_messages_tables.py](../alembic/versions/7b411c337dff_add_chat_sessions_and_messages_tables.py)）。升级前逐项核对：

- `down_revision` 准确接在 `b199249b3480`（`reading_notes`）之后，不动前 6 张表；
- `upgrade()` 先建父表 `chat_sessions`，再建子表 `chat_messages`，`ondelete='CASCADE'`、`server_default='新对话'`、3 条 `CheckConstraint` 与唯一约束齐全；
- `downgrade()` 反向先删 `chat_messages`，再删 `chat_sessions`，避免外键约束拦截。

确认无误后依次升级开发库与测试库：

```bash
# 1. 升级开发库 memory_v2
uv run alembic upgrade head
uv run alembic current

# 2. 不改 .env，在子 shell 临时切换 DATABASE_URL 升级测试库 memory_v2_test
(set -a && source .env && export DATABASE_URL="$TEST_DATABASE_URL" && uv run alembic upgrade head && uv run alembic current)
```

---

## 4. 这一步亲眼踩到的 3 个坑

### 坑 1：Docker PostgreSQL 容器未启动就跑 `--autogenerate`

Alembic 的 `--autogenerate` 不是纯离线读 Python 文件，它必须先连上开发库读取现有真实 schema，再与 `Base.metadata` 对比算差异。容器没启动时会直接报连接拒绝错误，每次生成迁移前先确认 `docker compose ps` 中 `postgres` 处于 `Up` 状态。

### 坑 2：必填列误写成 `nullable=True`

手顺复制可空字段时，容易把本该必填的外键或内容列标成 `nullable=True`：

```python
# ❌ 放任数据库写入 user_id / role / content 为 NULL 的脏记录
user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

# ✅ 与非空类型注解 Mapped[str] 对齐，由数据库约束兜底
user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
```

### 坑 3：`CheckConstraint` 字符串里的拼写错误（`'systeam'`）

`CheckConstraint` 里的 SQL 条件是普通字符串，Python 解释器和类型检查器都不会校验里面的英文拼写。一旦 `'systeam'` 写进了迁移脚本并升级到数据库，后续每次插入正常的 `role='system'` 都会撞约束炸 `IntegrityError`：

```python
# ❌ 字符串拼写错误不会在写代码时报错，直到写入数据库才暴雷
CheckConstraint("role IN ('systeam', 'user', 'assistant', 'tool')", name="role_valid")

# ✅ 生成迁移脚本后，必须逐行肉眼核对所有 CheckConstraint 原文
CheckConstraint("role IN ('system', 'user', 'assistant', 'tool')", name="role_valid")
```

---

## 5. 30 秒速查 Q&A

### Q1：为什么不能只靠 `created_at` 给同一会话里的消息排序？

PostgreSQL 的 `func.now()` 返回的是“当前事务开始时间”。同一事务里插入的 `user` 和 `assistant` 两条消息 `created_at` 完全一样，排序可能错位，必须靠会话内严格递增的 `seq` + `UniqueConstraint("session_id", "seq")` 兜底。

### Q2：删除 `chat_sessions` 时，里面的 `chat_messages` 为什么用 `CASCADE` 而不是 `SET NULL`？

消息离开所属会话没有独立存在意义，属于附属记录，设 `ondelete="CASCADE"` 随会话级联清理最干净（区别于长篇读书笔记 `reading_notes` 的 `SET NULL`）。

### Q3：`CheckConstraint` 里的 SQL 字符串写错字（如 `'systeam'`），为什么代码能正常跑进迁移？

`CheckConstraint` 接收普通字符串，Python 和类型检查器不会校验里面的 SQL 拼写；生成迁移脚本后必须逐行肉眼核对约束原文，否则升级后一插合法数据就会炸 `IntegrityError`。
