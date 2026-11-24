# 模块 07：PostgreSQL 方言与同步异步

最近更新：2026-11-23

“选用 PostgreSQL”和“选用同步还是异步 SQLAlchemy”是两件完全独立的事。本篇先厘清同步阻塞与事件循环调度的边界、说明何时值得引入 async 及其代价，再用 PostgreSQL 方言独有的 `ON CONFLICT DO NOTHING` 处理唯一键冲突。

> 前置基础：[结构约束与关系拆分](02-结构约束与迁移.md) · [关系加载策略与查询成本](04-加载策略与查询成本.md)

---

## 1. 先分清两个独立维度

| 维度 | 决定什么 | 本阶段选择 |
|---|---|---|
| **数据库与方言** | SQL 语法、数据类型、约束、索引与方言特性 | 本机 PostgreSQL（`psycopg`） |
| **执行模型** | 等待数据库 I/O 期间，Python 如何调度其他工作 | 同步 `Engine`、`Connection`、`Session` |

从 SQLite 切到 PostgreSQL 不会让 Python 变成异步；把同步 SQLAlchemy 改成异步，也不会改变 PostgreSQL 的约束、索引或事务隔离语义。

---

## 2. 同步等待：`execute()` 返回前控制流不会继续

同步执行规定的是**调用者的控制流**：发出数据库调用后，当前函数必须等到服务器返回结果，才能执行下一行代码。用 PostgreSQL 的 `pg_sleep(seconds)` 可以清晰观察这段等待：

```python
from time import perf_counter
from sqlalchemy import text

with engine.connect() as connection:
    print("1. 准备让数据库等待 2 秒")
    started_at = perf_counter()

    # pg_sleep 返回 void，结果仍是 1 行 1 列，可用 scalar_one() 消费
    connection.execute(text("SELECT pg_sleep(:seconds)"), {"seconds": 2}).scalar_one()

    print(f"2. 数据库等待结束，约 {perf_counter() - started_at:.2f} 秒")
    print("3. 后续任务现在开始")
```

运行输出顺序：

```text
1. 准备让数据库等待 2 秒
SELECT pg_sleep(%(seconds)s)
（约 2 秒等待）
2. 数据库等待结束，约 2.00 秒
3. 后续任务现在开始
```

**准确理解“阻塞”的范围**：

- 等待发生在数据库端，客户端线程停在同步 `execute()` 等响应；这**只阻塞当前调用线程**，不会冻结其他线程、其他进程或数据库的其他连接。
- 一次性脚本本来就要等查询完成，同步写法最直接；但如果把同步 `execute()` **直接跑在 `asyncio` 事件循环所在线程**里，等待期间同一事件循环上的其他协程就无法及时切换。
- `pg_sleep()` 是只读调用，退出 `engine.connect()` 时日志里的隐式 `BEGIN` / `ROLLBACK` 只是未提交事务的正常清理。

---

## 3. 事件循环调度：`async def` 不会自动把同步调用变异步

事件循环采用协作式调度：只有当前任务遇到真正的 `await` 让出点，循环才能切去跑同线程里的其他任务。仅仅把函数写成 `async def`，内部仍调同步 `execute()`，并不会变成异步 I/O。

对照脚本 `24_event_loop_blocking.py` 的两组写法（两组均先同时创建任务 A 与任务 B，控制单一变量）：

```python
# 第一组：协程内直接调同步 execute("SELECT pg_sleep(2)")，等待期间无 await 让出点
async def run_sync_case() -> None:
    started_at = perf_counter()
    wait_task = asyncio.create_task(sync_wait_in_coroutine(started_at))
    other = asyncio.create_task(other_task(started_at))
    await wait_task
    await other

# 第二组：A 在 await asyncio.sleep(2) 处主动让出控制权，事件循环切去推进 B
async def run_async_case() -> None:
    started_at = perf_counter()
    wait_task = asyncio.create_task(async_wait(started_at))
    other = asyncio.create_task(other_task(started_at))
    await wait_task
    await other
```

两组时间线对比：

```text
第一组（同步 SQL 占死事件循环线程）：
  B 开始 (0.00s, 遇 sleep(0.2) 让出) -> A 同步开始 (0.00s) -> A 同步结束 (2.00s) -> B 到期却被推迟到 2.00s 才恢复结束

第二组（await 让出事件循环）：
  B 开始 (0.00s) -> A 异步开始 (0.00s) -> B 准时结束 (0.20s) -> A 结束 (2.00s)
```

> **实验边界说明**：第二组用 `asyncio.sleep()` 模拟异步等待点，用来直观验证**协作式让出点如何决定同循环任务的响应延迟**，不用于推导异步数据库吞吐量。

### `asyncio.create_task()` 两个常见错误

1. **必须传协程对象，不是函数**：写 `asyncio.create_task(async_wait())`（带括号调用得到协程），不能写 `create_task(async_wait)`，也不能传普通 `def` 函数。
2. **并发调度必须先全创建、再统一 `await`**：如果写成 `await create_task(a())` 再 `create_task(b())`，实际仍是串行等待。

---

## 4. 何时引入 async SQLAlchemy？配套成本是什么

判断标准不是“async 更高级”，而是**等待数据库期间，同一事件循环是否还有大量其他任务需要并发调度**：

| 场景 | 选型建议 | 原因 |
|---|---|---|
| 一次性脚本、批处理、常规同步 CRUD | **保持同步** | 代码最简洁；在 Stage 1（`memory-sqlalchemy`）中，同步 ORM 配合 FastAPI `def` 路由由线程池托管，完全够用 |
| 高并发 async Web 服务 / 并发外部 I/O / SSE 流式 | **评估引入 async** | 事件循环需在等待 I/O 时持续响应其他请求与流式推送 |
| 单条 SQL 本身在数据库里执行慢 | **先查 SQL、索引与 `EXPLAIN`** | async 只改变等待时的调度，**不会让慢 SQL 变快** |

### async SQLAlchemy 的配套成本

引入 async 不是给现有代码随手加 `await`，必须整套替换驱动、入口与加载习惯：

| 同步组件 | async 对应组件 |
|---|---|
| `create_engine()` | `create_async_engine()`（搭配异步驱动） |
| `Session` / `sessionmaker` | `AsyncSession` / `async_sessionmaker` |
| `session.execute(...)` / `commit()` | `await session.execute(...)` / `await session.commit()` |
| `engine.dispose()` | `await engine.dispose()` |

**两个容易踩的坑**：

- **禁止隐式懒加载 I/O**：async ORM 中访问未加载关系或过期属性无法像同步那样悄悄发 SQL，必须提前用 `selectinload()` 等显式加载，或配 `expire_on_commit=False`。
- **`AsyncSession` 不可跨并发任务共享**：单个 `AsyncSession` 绑定一条有状态事务，并发任务必须各自持独立 Session。

---

## 5. PostgreSQL 方言：`INSERT ... ON CONFLICT DO NOTHING`

模块 02 中，插入重复 `source_url` 会触发 `UniqueConstraint` 抛 `IntegrityError` 并迫使当前事务回滚。PostgreSQL 提供方言级语句，直接把“唯一键冲突就跳过”交给数据库执行：

```sql
INSERT INTO source_reading_notes (...)
VALUES (...)
ON CONFLICT (source_url) DO NOTHING
RETURNING id;
```

在 SQLAlchemy 中必须导入 **PostgreSQL 方言专用 `insert`**（不是通用的 `sqlalchemy.insert`）：

```python
from sqlalchemy.dialects.postgresql import insert

statement = (
    insert(SourceNote.__table__)
    .values(
        book_title="PostgreSQL 方言",
        content="相同 URL 冲突时跳过",
        source_url=source_url,
    )
    .on_conflict_do_nothing(index_elements=["source_url"])
    .returning(SourceNote.__table__.c.id)
)

with engine.begin() as connection:
    first_id = connection.execute(statement).fetchone()   # 首次插入：(3,)
    second_id = connection.execute(statement).fetchone()  # 唯一冲突被跳过：None
```

| 方法 | 职责 | 是否发 SQL |
|---|---|---|
| `postgresql.insert(table)` | 构造 PostgreSQL 专用 `INSERT` | 否 |
| `.values(...)` | 指定列值（自动绑定参数） | 否 |
| `.on_conflict_do_nothing(index_elements=[...])` | 指定按哪个唯一索引判定冲突，冲突时跳过 | 否 |
| `.returning(table.c.id)` | 仅返回**实际写入**行的主键 | 否 |
| `connection.execute(statement)` | 发送 SQL 给 PostgreSQL | **是** |

### 必须记住的四条边界

1. **返回 `None` 是正常跳过，不是异常**：`RETURNING` 只输出实际插入的行，冲突跳过时 `.fetchone()` 得到 `None`，最终表里只有 1 行。
2. **不是“忽略一切错误”**：指定 `index_elements=["source_url"]` 只跳过该唯一索引冲突，`NOT NULL`、`CHECK`、类型错误依然正常抛错。
3. **不打断事务**：冲突跳过不会让事务进入失败状态，后续语句可以继续执行并正常 `COMMIT`（与 `IntegrityError` 必须 `rollback()` 不同）。
4. **强绑定方言，非跨库通用**：`sqlalchemy.dialects.postgresql.insert` 属于 PostgreSQL 专有语法，换库需查对应方言。此外，在 Stage 1（`memory-sqlalchemy`）处理并发创建共享书目时，也会用到 `ON CONFLICT` 避免“先查再插”的竞态窗口；更深层的行锁与隔离级别则留到并发专题展开。

---

## 对应脚本与资料

- 练习脚本（见 [阶段 2 运行入口](README.md#统一运行入口)）：
  - [23_sync_blocking.py](../unit-2/23_sync_blocking.py)（同步 `pg_sleep` 等待）· [24_event_loop_blocking.py](../unit-2/24_event_loop_blocking.py)（事件循环对照）
  - [25_postgresql_on_conflict.py](../unit-2/25_postgresql_on_conflict.py)（PostgreSQL `ON CONFLICT DO NOTHING`）
- 参考：[PostgreSQL：`pg_sleep`](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-DELAY) · [Python：`asyncio` 协程与任务](https://docs.python.org/3/library/asyncio-task.html) · [SQLAlchemy 2.1：Asynchronous I/O](https://docs.sqlalchemy.org/en/21/orm/extensions/asyncio.html) · [PostgreSQL `INSERT ... ON CONFLICT`](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html#insert-on-conflict-upsert) · [PostgreSQL：`INSERT`](https://www.postgresql.org/docs/current/sql-insert.html)
