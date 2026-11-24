# Memory v2 · 04：`yield` 依赖生命周期与同步/异步边界

最近更新：2026-11-24

把数据库 Session 接进 FastAPI 路由前，需要理清两件最容易踩坑的运行机制：
1. 为什么注入 Session 必须用生成器 `yield`？
2. 为什么同步 ORM 必须配 `def` 路由，而后续调 LLM/SSE 又要用 `async def`？

---

## 1. 为什么注入 Session 必须用 `yield`

Python 的 `yield` 和 JS 的 `function* () { yield x; }` 一样：执行到 `yield` 时**暂停**并交出值，等调用方用完再从下一行**恢复执行**。

FastAPI 依赖如果不用 `yield`，会有两种翻车：

- **`with SessionLocal() as db: return db`**：`return` 会先退出 `with`，路由还没拿到 `db`，Session 就已经被关掉了。
- **直接 `return SessionLocal()`**：路由用完（尤其是中途抛异常）后没人关 Session，连接池很快漏光。

用 `yield` 把“请求前建、响应后必关”包成一个完整上下文：

```python
from collections.abc import Generator
from sqlalchemy.orm import Session


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()   # 1. 进入路由前：创建本次请求专属 Session
    try:
        yield db          # 2. 暂停：把 db 注入给路由和下游依赖使用
    finally:
        db.close()        # 3. 响应结束后（无论正常还是抛异常）：必关闭归还连接池
```

如果省略 `try/finally`（直接 `yield db; db.close()`），路由一旦抛 `HTTPException` 或数据库错误，FastAPI 会把异常抛回 `yield db` 处，生成器直接终止，`db.close()` 永远不会执行。

正式代码利用 `Session` 自带的上下文管理器，等价且更简洁：

```python
def session_generator(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    with session_factory() as db:
        yield db
```

> **铁律**：**每个请求必须独立一个 Session，绝不全局复用同一个 Session**。Session 承载事务和 Identity Map 缓存，非线程安全；跨请求复用的是底层 `Engine` 连接池。

---

## 2. 同步 ORM 为什么必须配 `def`，不能写 `async def`

FastAPI（底层 Starlette + Uvicorn）运行在一个**单线程事件循环（Event Loop）**上，机制与 Node.js 一致：

| 路由 / 依赖写法 | FastAPI 执行位置 | 调用同步 SQLAlchemy（同步 `psycopg`）的后果 |
|---|---|---|
| `def` | 自动丢进 AnyIO **后台线程池** | 正常并发，不阻塞主事件循环 |
| `async def` | 直接跑在**主事件循环线程** | 同步等待数据库直接卡死整个事件循环，所有并发请求一起排队 |

就像在 Node.js 主线程调用 `fs.readFileSync()` 会卡死整个服务一样——**只要里面用了同步 ORM，路由和 `get_db()` 依赖都必须写 `def`**。

---

## 3. 既然 `def` 线程池能并发，为什么 AI 阶段又要用 `async def`？

两种模型面向不同耗时的等待：

- **线程池（`def`）**：AnyIO 默认只有 **40 个线程**。普通数据库 CRUD 只要几毫秒，40 个线程每秒能扛几千并发，完全够用。
- **事件循环（`async def` + 异步客户端）**：调 LLM API 往往要等 **5～30 秒**，一条 SSE 流式对话可能挂着几分钟。如果每个长连接都死占 1 个线程干等网络回包，41 个并发用户就会把线程池占满，连 `/health` 都打不开。

用 `async def` 搭配异步 HTTP 客户端（如 `httpx.AsyncClient`），遇到 `await` 等模型吐字时立刻把主线程让给其他请求，单线程就能同时挂起成百上千条长连接。

---

## 参考资料

- [FastAPI：Dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)
- [FastAPI：Concurrency and async / await](https://fastapi.tiangolo.com/async/)
