# 模块07 · PostgreSQL 与同步异步

最近更新：2026-11-19

> **本模块问题**
>
> 主线和执行模型如何按实际需求选择？

## 范围

- PostgreSQL 方言与类型
- 并发写入的入门现象
- 同步 Session 的适用边界
- async SQLAlchemy 的引入条件与成本

## 先分清两个独立问题

“使用 PostgreSQL”和“使用同步或异步 SQLAlchemy”不是同一个选择。

| 问题 | 它决定什么 | 本阶段的答案 |
|---|---|---|
| 数据库与方言 | SQL、数据类型、约束、索引和 PostgreSQL 特性如何表达 | 本机 PostgreSQL |
| 执行模型 | 等待数据库响应时，当前程序如何调度其他工作 | 当前使用同步 Engine、Connection 和 Session |

把数据库从 SQLite 换成 PostgreSQL，不会自动让 Python 代码变成异步；把同步 SQLAlchemy 换成异步 SQLAlchemy，也不会自动改变 PostgreSQL 的约束、索引或事务语义。

本篇先观察 PostgreSQL 方言和同步等待的实际行为，再用事件循环对照说明调度影响。最后才讨论何时值得引入 async；示例中的等待工具用于隔离机制，不等于真实业务吞吐测试。

数据库调用当前都用同步接口；`db.py` 用 `create_engine()` 和普通 `sessionmaker`。`24_event_loop_blocking.py` 的异步部分只用来观察调度，不把同步驱动改成 async ORM。

## 同步等待：数据库未返回，当前流程不能越过 execute

同步执行并不意味着“数据库瞬间完成”。它规定的是调用者的控制流：**调用数据库操作后，当前函数要等到结果返回，才继续运行下一行。**耗时可能来自数据库计算、锁等待、网络或驱动，不等于 CPU 一直在做计算。

为了单独观察这段等待，可以使用 PostgreSQL 的 `pg_sleep(seconds)`：

```python
from time import perf_counter

from db import engine
from sqlalchemy import text

with engine.connect() as connection:
    print("1. 准备让数据库等待 2 秒")
    started_at = perf_counter()

    statement = text("SELECT pg_sleep(:seconds)")
    result = connection.execute(statement, {"seconds": 2})
    value = result.scalar_one()

    print(f"2. 数据库等待结束，约 {perf_counter() - started_at:.2f} 秒")
    print("3. 后续任务现在开始")
```

这里的 `pg_sleep()` 是 **PostgreSQL 函数**，不是 Python 的 `time.sleep()`。数据库端等待时，客户端的同步 `execute()` 仍要等服务器响应，后续 `scalar_one()` 和打印不会先运行。这个例子隔离“请求结果未返回”的时间，不模拟实际查询性能。

`pg_sleep()` 的返回值类型是 `void`，但查询结果仍是一行一列，因此可以用 `scalar_one()` 读取这个值。打印它时会看到空字符串或空行，这不表示查询没有执行。

实际运行顺序为：

```text
1. 准备让数据库等待 2 秒
SELECT pg_sleep(...)
（约 2 秒等待）
2. 数据库等待结束，约 2.00 秒
3. 后续任务现在开始
```

这证明的是**当前调用线程中的同步顺序**，不是“整台计算机都被冻结”。其他线程、其他进程以及数据库里其他连接仍可能独立工作；若调用发生在事件循环所在的线程，才会影响同一线程上的任务调度。

## 普通脚本可接受，不代表事件循环也可接受

如果这是一次性脚本，等待 2 秒通常没有问题：脚本本来就需要查询结果，等它完成再继续是合理行为。

如果这段同步调用直接运行在 `asyncio` 的事件循环线程里，情况就不同。事件循环需要在多个任务之间切换；同步数据库调用占住当前线程等待时，事件循环无法在同一线程及时运行其他任务。

所以要区分三件事：

```text
同步调用阻塞当前流程                 本切片已观察
同步调用是否阻塞其他线程或进程        不能由此推出
同步调用是否阻塞事件循环中的其他任务  需要结合运行位置判断
```

不要从“async/await 更高级”推出“所有数据库代码都应改成异步”。只有当程序确实需要让同一执行流程在等待 I/O 时调度其他任务，异步才有明确收益。独立脚本、简单批处理和低并发内部工具可以继续使用同步 SQLAlchemy。

## 本切片的事务边界

`pg_sleep()` 是只读观察，没有修改业务表。`engine.connect()` 中执行查询后仍会出现隐式 `BEGIN`；连接上下文结束时，未提交的查询事务由 `ROLLBACK` 结束。这是连接清理，不是“撤销了等待”，也不表示数据库中有一条数据被回滚。

本模块暂不引入 `create_async_engine()`、`AsyncSession` 或 async ORM 改写。先建立“等待发生在哪里、谁会受影响”的判断依据，再决定是否值得承担异步写法的配套成本。

## 事件循环对照：先看脚本顺序，再判断等待的影响

仅把函数写成 `async def`，不会把函数体中的同步 `execute()` 改造成异步调用。事件循环采用协作式调度，只有当前任务到达可让出控制权的等待点，循环才能在同一线程运行其他任务；阻塞调用若占住这条线程，其他任务不能按时获得调度。

可以用两个任务观察这个差别：

- 任务 A 等待 2 秒。
- 任务 B 等待 0.2 秒后打印结束时间。

第一组中，在事件循环线程执行同步 `SELECT pg_sleep(2)`。本脚本在等待之后才创建 B，时间线显示同步调用后面的 Python 代码不能继续；第二组先创建两项，再观察可以让出控制权的等待。可运行入口是 `run_exercise.py 23-25`，以下为 `24_event_loop_blocking.py` 中的续接片段：

```python
async def run_sync_case() -> None:
    started_at = perf_counter()
    sync_database_wait(started_at)
    other = asyncio.create_task(other_task(started_at))
    await other
```

脚本的预期时间线如下，具体耗时会浮动：

```text
A：同步数据库等待开始，0.00 秒
A：同步数据库等待结束，2.00 秒
B：其他任务开始，2.00 秒
B：其他任务结束，2.20 秒
```

这组输出直接证明的是：同步调用返回前，程序还没有走到创建 B 的下一行。它没有测量“已经就绪的 B 被阻塞”这一情形。事件循环规则告诉我们，如果同步调用占住事件循环线程，循环要等它返回、控制权交回后才能运行其他任务；这是根据运行机制作出的推论，不是本段时间线单独测出的现象。

第二组中，任务 A 改成：

```python
async def async_wait() -> None:
    print("A：异步等待开始")
    await asyncio.sleep(2)
    print("A：异步等待结束")
```

并先创建两个任务，再等待它们完成：

```python
wait_task = asyncio.create_task(async_wait())
other = asyncio.create_task(other_task(started_at))

await wait_task
await other
```

这一组的预期时间线为：

```text
A：异步等待开始
B：其他任务开始，0.00 秒
B：其他任务结束，0.20 秒
A：异步等待结束
```

`await asyncio.sleep(2)` 暂停的是任务 A，同时把执行权交还事件循环。由于 B 已经在前面创建，事件循环可以在 A 等待期间运行 B；所以 B 不必等任务 A 满 2 秒。

两组同时改变了等待方式和任务创建顺序，因此只能分别观察“下一行何时执行”和“让出后可调度已有任务”。第二组使用 `asyncio.sleep()`，没有执行异步 SQL；不能把它当作异步数据库吞吐测试或性能结论。

## `create_task()` 与 `await` 的职责

`asyncio.create_task()` 接收的是**协程对象**，不是普通函数：

```python
async def async_wait() -> None:
    await asyncio.sleep(2)

task = asyncio.create_task(async_wait())
```

以下两种写法都不符合要求：

```python
asyncio.create_task(async_wait)       # 传入的是函数，不是调用后得到的协程对象
asyncio.create_task(sync_database_wait)  # 普通 def 不是协程函数
```

需要同时调度多个任务时，先创建任务，再等待：

```python
first = asyncio.create_task(first_task())
second = asyncio.create_task(second_task())
await first
await second
```

如果写成“创建第一个 → `await` 第一个完成 → 创建第二个”，就失去了观察两个任务交替执行的机会。

本实验只使用 `asyncio.sleep()` 理解让出执行权，**没有声称 `await` 能把同步 SQLAlchemy 调用变成异步数据库调用**。真正的 async SQLAlchemy 还需要兼容的异步驱动、Engine、Connection/Session 和结果读取方式，并处理 ORM 隐式 I/O 等配套问题。

## async SQLAlchemy 的引入条件与成本

判断是否引入 async，先问“程序是否需要在等待数据库时调度其他任务”，不要先问“async 是否更高级”。

| 场景 | 判断 | 理由 |
|---|---|---|
| 一次性导入脚本、简单批处理 | 通常继续同步 | 没有事件循环或其他请求需要及时调度，同步代码更直接 |
| async Web 服务中需要及时响应其他请求 | 有明确的 async 动机 | 慢查询期间，同一事件循环仍需运行其他任务 |
| 单条 SQL 在 PostgreSQL 中执行慢 | 先检查 SQL、索引与执行计划 | async 改变等待时的调度，不会自动优化查询本身 |

async SQLAlchemy 不是给现有代码零散添加 `await`，而是需要配套修改：

| 当前同步对象 | async 对应对象或操作 |
|---|---|
| `create_engine()` | `create_async_engine()` |
| `Session` / `sessionmaker` | `AsyncSession` / `async_sessionmaker` |
| `session.execute(...)` | `await session.execute(...)` |
| `session.commit()` | `await session.commit()` |
| `engine.dispose()` | `await engine.dispose()` |

模块4讲过，ORM 懒加载和过期属性访问可能隐式发 SQL。async ORM 中不能把这种隐式 I/O 当作普通同步属性访问照搬，需要提前加载或使用相应的异步读取方式。此外，一个 `AsyncSession` 仍代表一个有状态的数据库事务，不能随意共享给多个并发任务。

因此，本阶段保留现有同步模型与脚本，只建立引入条件与配套成本的判断。真正的 async 实现应由清楚的调度需求触发，再按依赖、Engine、Session、隐式 I/O 和资源关闭完整学习，不需要为了函数带有 `async` 就改写整个项目。

## PostgreSQL 方言：唯一冲突时跳过

模块2使用普通 ORM 插入时，重复 `source_url` 会触发唯一约束异常，需要回滚。PostgreSQL 还提供另一种明确的需求表达：**尝试插入；如果指定唯一键冲突，就跳过这次插入。**

SQL 形态是：

```text
INSERT INTO source_reading_notes (...)
VALUES (...)
ON CONFLICT (source_url) DO NOTHING;
```

SQLAlchemy 需要使用 PostgreSQL 方言的 `insert()`，而不是通用 Core 的 `sqlalchemy.insert()`：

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
```

这些调用只构造语句；`connection.execute(statement)` 才执行：

| API | 职责 | 执行 SQL 吗 |
|---|---|---|
| 方言 `insert(table)` | 创建 PostgreSQL 专用 `INSERT` 构造器 | 否 |
| `.values(...)` | 提供待插入的列和绑定参数 | 否 |
| `.on_conflict_do_nothing(index_elements=[...])` | 指定用哪个唯一索引识别冲突，并在冲突时跳过 | 否 |
| `.returning(table.c.id)` | 要求返回实际插入行的 ID | 否 |
| `connection.execute(statement)` | 把语句发送给数据库 | 是 |

在 `source_url` 有唯一约束、第一次尚不存在该 URL 的前提下，连续执行两次的预期结果为：

```text
第一次返回的 id： (3,)  # 示例；序列生成的具体编号可变
第二次返回的结果： None
该 URL 最终行数： 1
COMMIT
```

日志中仍有两条 `INSERT`。第二次不是 Python 或 SQLAlchemy 执行失败，而是 PostgreSQL 执行语句时识别唯一冲突，按照 `DO NOTHING` 跳过插入。`RETURNING` 只返回实际插入或更新的行，所以第二次 `.fetchone()` 得到 `None`。

这里也不能把“跳过”理解成“忽略一切错误”：

- 指定 `index_elements=["source_url"]`，处理的是与该唯一索引对应的冲突。
- `NOT NULL`、`CHECK`、类型转换等其他错误仍可能正常抛出。
- 冲突跳过后事务可以继续并提交；这与普通唯一约束异常导致事务需要回滚不同。

方言对象表达的是 PostgreSQL 能力，不能把它当成跨数据库通用语法。即使其他数据库存在类似的冲突处理功能，也需要使用对应方言和语义重新确认，而不是直接复用 `sqlalchemy.dialects.postgresql.insert`。

## 本模块的并发边界

`ON CONFLICT` 把冲突处理放进数据库执行的一条语句中，不等同于 Python 先查再插。但本阶段只观察单连接下的冲突结果，没有据此宣称已经掌握 PostgreSQL 锁、隔离级别或完整并发控制。

当前需要建立的判断是：**数据库方言决定能表达什么；事务决定这些操作如何成功或失败；同步异步决定等待时如何调度。三者相关，但不能互相替代。**

## 参考资料

- [PostgreSQL：延时执行函数 `pg_sleep`](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-DELAY)
- [Python：`asyncio` 协程与任务](https://docs.python.org/3/library/asyncio-task.html)
- [SQLAlchemy：Asynchronous I/O (asyncio)](https://docs.sqlalchemy.org/en/21/orm/extensions/asyncio.html)
- [SQLAlchemy：PostgreSQL `INSERT ... ON CONFLICT`](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html#insert-on-conflict-upsert)
- [PostgreSQL：`INSERT` 与 `ON CONFLICT`](https://www.postgresql.org/docs/current/sql-insert.html)
