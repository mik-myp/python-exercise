# Memory v2 · 06：`yield` 依赖生命周期与同步/异步边界

最近更新：2026-11-30

数据库表通过 Alembic 落库后，接下来要把 `SessionLocal` 接进 FastAPI。但在写第一条正式业务路由之前，必须先把两个直接决定服务会不会“卡死”或“连库爆池”的底层机制搞透：

- 为什么每个请求都要用 `yield` 依赖单独拿一个 `Session`？
- 用同步 SQLAlchemy 时，路由和依赖到底该写 `def` 还是 `async def`？

---

## 1. 为什么不能全局共享一个 `Session`？

先看一个新手最容易写出的灾难代码：

```python
# ❌ 致命错误：把 Session 做成全局变量，所有请求共用一份
db = SessionLocal()

@app.get("/api/v2/demo")
def demo():
    return db.execute(text("SELECT 1")).scalar()
```

这样写会同时踩爆三个雷：

### 1.1 线程不安全

FastAPI 会并发处理多个请求，SQLAlchemy 的 `Session` 明确不是线程安全的。多个请求并发读写同一个 `Session`，会直接触发内部状态错乱或底层驱动崩溃。

### 1.2 事务串台

请求 A 写了一半还没提交，请求 B 顺手执行 `commit()` 或 `rollback()`，就会把 A 的半成品数据一并提交或清掉。

### 1.3 连接泄漏与脏缓存

一个 `Session` 长期不关闭，内部的 Identity Map（对象缓存）会越积越大，还会一直占着连接池里的数据库连接不归还，最终把连接池打爆。

> **铁律：`engine` 全局唯一（管连接池），`Session` 按请求独享（用完即关，绝不跨请求共享）。**

---

## 2. Python 生成器 `yield` 怎么工作？

如果每个路由函数里都手动写 `with SessionLocal() as db:`，既重复，后续做自动化测试时也没法通过 FastAPI 的 `dependency_overrides` 把开发库替换成测试库。

FastAPI 的解法是 **带 `yield` 的依赖函数**。要看懂它，先用前端最熟悉的 `function*` 来类比：

- 普通函数遇到 `return` 就彻底结束，局部变量全部销毁。
- 函数体内只要出现 `yield`，它就变成了一个**生成器函数**（对应 JS/TS 的 `function*`）。调用它时**函数体不会立刻执行**，而是先返回一个生成器对象。
- 每次调用 `next(gen)`，代码才往前跑，遇到 `yield x` 就**原地暂停**并把 `x` 交出去；下次再调用 `next(gen)`，再从 `yield` 的**下一行**接着往下跑，直到结束。

看一段 6 行最小演示：

```python
def demo_gen():
    print("1. yield 之前：准备资源")
    yield "一个 Session 对象"
    print("3. yield 之后：清理资源")

gen = demo_gen()        # 此时什么都不会打印！
val = next(gen)         # 打印 "1. ..."，暂停在 yield，val 拿到字符串
print("2. 业务中：", val)
next(gen, None)         # 从暂停处恢复，打印 "3. ..." 并结束
```

终端输出顺序非常直观：

```text
1. yield 之前：准备资源
2. 业务中： 一个 Session 对象
3. yield 之后：清理资源
```

---

## 3. FastAPI 如何托管 `get_db` 的生命周期？

把这个“暂停 + 恢复”机制交给 FastAPI 的 `Depends`，就得到了完整的 **每请求 Session 生命周期**。在 [app/deps.py](../app/deps.py) 中只需写这几行：

```python
from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """为每个 HTTP 请求提供独立数据库 Session，请求结束后自动关闭归池。"""
    # 用 yield 生成器把“开连接 → 交给路由 → 自动关连接”串成完整生命周期：
    # 1. 请求进来时打开 with SessionLocal()，在 yield db 处暂停并把独享 db 注入路由参数
    # 2. 路由执行完毕（不管正常 return 还是抛 HTTPException/500），FastAPI 恢复执行退出 with 块
    # 3. 退出 with 自动触发 db.close()：回滚未提交的事务、清缓存、把底层连接归还给 engine 连接池
    with SessionLocal() as db:
        yield db
```

如果你觉得 `with` 藏了一点细节，可以对照它的等价展开写法：

```python
def get_db() -> Generator[Session, None, None]:
    # 1. 每个请求现建一个全新 Session
    db = SessionLocal()
    try:
        # 2. 暂停在这里，把 db 借给路由函数跑业务
        yield db
    finally:
        # 3. 无论路由正常返回还是中途抛异常，都会回到这里兜底关闭归池
        db.close()
```

### 一次 HTTP 请求的完整时间轴

1. **请求进入**：FastAPI 发现路由声明了 `Depends(get_db)`，于是调用 `get_db()` 并执行到 `yield db` 暂停，把刚建好的 `db` 注入路由参数。
2. **业务执行**：路由函数拿着这个独享的 `db` 查询、写入、按需 `commit()` 或 `rollback()`。
3. **收尾清理**：路由返回（或者中途抛出 `HTTPException` / `500` 异常）后，FastAPI 自动恢复执行 `yield` 之后的代码，触发 `with` 退出（即 `db.close()`）。
4. **连接归池**：`db.close()` 会自动回滚任何还没提交的事务，清理 Session 缓存，并把底层数据库连接安全归还给 `engine` 的连接池，供下一个请求复用。

### 几个必须搞清的细节

#### 类型注解 `Generator[Session, None, None]` 三个参数是什么意思？

Python 规定 `Generator[YieldType, SendType, ReturnType]` 依次表示：

| 位置 | 含义 | `get_db` 中的值 |
|---|---|---|
| 第 1 个 | `yield` 吐出去的值类型 | `Session` |
| 第 2 个 | 外部通过 `.send()` 传回的值类型 | `None`（用不到） |
| 第 3 个 | 生成器最后 `return` 的值类型 | `None`（没有返回值） |

#### 为什么不在 `get_db` 里统一自动 `db.commit()`？

只读 `GET` 接口本来就不需要提交事务；写接口往往需要精确控制提交时机（例如 `commit()` 时捕获唯一约束冲突，先 `rollback()` 再转成 `409`，第 07 篇会写到）。

让 `get_db` 只管“开 Session + 兜底关闭回滚”，把 `commit()` 交给具体的写操作自己决定，边界最干净、最不易出隐蔽 bug。

#### 路由抛异常时，`finally` / `with` 真的会执行吗？

会。FastAPI 内部会把路由抛出的异常用 `gen.throw(exc)` 抛回 `yield` 暂停的位置，从而稳稳触发 `finally` 或 `with` 的 `__exit__`，保证哪怕接口报错 500 也不会泄漏数据库连接。

> **注意**：`yield` 之后的清理代码只做资源释放（如 `db.close()`），不要在这里再抛出业务 `HTTPException` 试图改写响应。

---

## 4. `def` 与 `async def` 的运行边界

和 Node.js / 浏览器一样，运行 FastAPI 的 ASGI 服务器（`uvicorn`）底层是一个 **单线程 `asyncio` 事件循环（Event Loop）**。

FastAPI 收到请求后，会根据你的路由和依赖函数是 `def` 还是 `async def`，走完全不同的两条执行路径：

| 写法 | 执行位置 | 适用场景 | 踩雷后果 |
|---|---|---|---|
| `async def` | 直接跑在 **主事件循环线程** | 内部全是非阻塞 `await`（如 `httpx.AsyncClient`、SSE 流式、异步数据库驱动） | 里面一旦调用同步阻塞代码，**整个服务卡死**，所有并发请求串行排队 |
| `def`（普通函数） | FastAPI 自动丢进 **AnyIO 线程池**（默认最多 40 线程） | 同步阻塞 I/O（如同步 SQLAlchemy + `psycopg`、同步文件读写） | 每个请求占用一个工作线程，主事件循环保持自由，互不阻塞 |

### 代码对照：一字之差，并发耗时差 N 倍

假设有 3 个用户同时请求接口，每次数据库查询耗时 1 秒：

```python
import time
from fastapi import FastAPI

app = FastAPI()

# ❌ 灾难写法：async def 里放同步阻塞操作（同步 SQLAlchemy 同理）
@app.get("/bad")
async def bad_route():
    time.sleep(1)  # 卡死主事件循环！3 个并发请求共耗时 ~3 秒
    return {"ok": True}

# ✅ 正确写法：同步阻塞操作用普通 def，交给线程池并发跑
@app.get("/good")
def good_route():
    time.sleep(1)  # 各自在线程池独立等待，3 个并发请求总耗时 ~1 秒
    return {"ok": True}
```

### 本项目的清晰分工规则

- **Stage 1（同步 SQLAlchemy）**：`get_db` 依赖和所有查库的路由函数，**统一使用普通 `def`**。
- **Stage 2+（大模型调用与 SSE 流式）**：使用异步 HTTP 客户端（`await httpx`）和流式响应的接口，再自然使用 `async def`。

> **一条红线：绝对不要在 `async def` 路由或 `async def` 依赖里，直接调用同步的 `SessionLocal()` 或 `db.execute(...)`。**

### 4.3 为什么不从一开始就全上异步 SQLAlchemy？

既然以后会有 `async def` 路由，为什么不干脆一开始就写 `async def get_db()`？要分清两层原因：

#### 技术机制层：`async def` 不会把同步驱动变异步

如果底层仍是同步 `SessionLocal`，把 `get_db` 硬写成 `async def`，连 `db.close()` 发给数据库的 `ROLLBACK` 网络 I/O 都会被拉回主事件循环线程里同步阻塞执行，反而更糟。

#### 架构选型层：常规 CRUD 瓶颈不在毫秒级查库

真要写 `async def get_db()`，必须整套换成 `create_async_engine` + `AsyncSession`。对常规 CRUD 先用同步 SQLAlchemy 是务实取舍：

| 维度 | 同步 SQLAlchemy（当前方案） | 异步 SQLAlchemy（`AsyncSession`） |
|---|---|---|
| **心智与踩坑成本** | 低，报错直观 | 高：禁隐式懒加载（易炸 `MissingGreenlet`）、须配 `expire_on_commit=False` |
| **外围生态复杂度** | Alembic、`pytest` + `TestClient` 开箱即用 | Alembic `env.py` 须异步包装、测试须配 `pytest-asyncio` 与事件循环隔离 |
| **真实性能瓶颈** | PostgreSQL 常规查询仅 1～5ms，线程池够扛常规 CRUD | 极高并发查库或连接紧张时才明显拉开差距 |

真正耗时 **5～30 秒**、会把线程池瞬间打满的是**调大模型 API 与 SSE 流式响应**。届时用 `async def` + 异步 HTTP 客户端挂在事件循环上等待大模型，流式前后几毫秒的查写库则可用 `anyio.to_thread.run_sync(...)` 安全卸载到线程池。

> **本质：`def` 与 `async def` 不是“低级 vs 高级”，而是“底层 I/O 是同步还是异步”的严格匹配。**

---

## 5. 最小应用入口：`app/main.py`

理解完 `get_db` 和 `def` 边界后，先搭起最简的 [app/main.py](../app/main.py)，把 [API.md](../API.md#get-health) 约定的健康检查跑通：

> **演进提示**：下面保留的是初版最小入口；第 07 篇会给它补上 `NoQuery` 与 `422` 脱敏处理器，第 23 篇会将业务路由拆分到 `app/routers/`。

```python
from fastapi import FastAPI

# 1. 创建全局 FastAPI 应用实例
app = FastAPI(title="Memory v2")


# 2. 健康检查存活探针：只证明 FastAPI 进程能正常响应 HTTP，不注入 get_db 避免耦合数据库
@app.get("/api/v2/health")
def check_health():
    """健康检查：确认应用可正常响应，不耦合数据库查询。"""
    return {"status": "ok", "version": "v2"}
```

### 为什么 `/api/v2/health` 里没有注入 `get_db`？

对照 [API.md](../API.md#get-health) 约定，`/health` 是轻量的存活探针（Liveness Probe），固定返回 `200` 与 `{"status": "ok", "version": "v2"}`。它只证明进程存活，不耦合数据库查询。

---

## 6. 启动与底层机制验证

### ① 启动 v2 服务并测健康检查

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录运行（v2 约定端口 `8002`，与 v1 的 `8001` 错开）：

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
```

另开终端请求健康检查：

```bash
curl http://127.0.0.1:8002/api/v2/health
```

预期返回：`{"status":"ok","version":"v2"}`，同时浏览器打开 `http://127.0.0.1:8002/docs` 能看到 Swagger UI。

### ② 亲眼验证 `get_db` 的正常关闭与异常兜底

在 `memory-sqlalchemy/` 目录运行一行命令，手动模拟 FastAPI 驱动生成器（包括“业务中途抛异常”的场景）：

```bash
uv run python -c '
from sqlalchemy import text
from app.deps import get_db

# 场景 1：正常完成
gen = get_db()
db = next(gen)
print("查库结果:", db.execute(text("SELECT current_database(), 1")).one())
print("关闭前 is_active:", db.is_active)
next(gen, None)
print("关闭后 in_transaction:", db.in_transaction())

# 场景 2：模拟路由中途抛异常
gen2 = get_db()
db2 = next(gen2)
db2.execute(text("SELECT 1"))
try:
    gen2.throw(RuntimeError("模拟业务异常"))
except RuntimeError as e:
    print("捕获异常:", e)
print("异常后 in_transaction:", db2.in_transaction())
'
```

仔细看终端里的 SQL 日志：

- 正常结束时，最后会自动打印 `ROLLBACK`（因为只读查询开启了隐式事务，关闭时自动回滚并归还连接）；
- 哪怕中途 `throw` 抛了异常，`with SessionLocal() as db:` 依然触发退出，`db2.in_transaction()` 变回 `False`，连接安全回池。

---

## 7. 30 秒速查 Q&A

### Q1：为什么绝不能把 `db = SessionLocal()` 写成全局变量供所有路由复用？

`Session` 非线程安全，全局共用会导致并发崩溃、请求间事务串台（A 还没提交被 B 回滚），还会持续占住连接池导致泄漏。正确姿势是 `engine` 全局唯一、`Session` 按请求独享。

### Q2：路由中途抛出 `HTTPException` 或 `500` 时，`get_db` 里的数据库连接会泄漏吗？

不会。FastAPI 会把异常用 `gen.throw()` 抛回 `yield` 暂停处，强制触发 `with SessionLocal() as db:` 的退出逻辑，自动回滚未提交事务并关闭归池。

### Q3：什么时候写 `def`，什么时候写 `async def`？

底层用同步阻塞 I/O（如同步 SQLAlchemy + `psycopg`）就写普通 `def`，让 FastAPI 自动丢进 AnyIO 线程池并发跑；只有全链路都是非阻塞 `await`（如 `httpx.AsyncClient`、SSE 流式）时才写 `async def`，绝不在 `async def` 里直接同步查库。

### Q4：为什么不在 `get_db` 里统一自动 `db.commit()`？

只读 `GET` 接口无需提交事务，写接口则需要自己精准控制 `commit()` 时机（比如捕获 `IntegrityError` 先 `rollback()` 再返 `409`）。`get_db` 只管“开 Session + 兜底关闭回滚”，边界最干净。
