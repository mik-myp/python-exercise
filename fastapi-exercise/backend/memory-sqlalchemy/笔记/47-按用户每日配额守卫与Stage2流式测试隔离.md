# Memory v2 · 47：按用户每日配额守卫与 Stage 2 流式测试隔离

最近更新：2026-12-09

Stage 2 收尾前，一方面利用现成的 `llm_call_logs` 账本补上零改表的**按用户每日调用配额守卫（`429`）**，防止单个账号无限刷接口烧光上游预算；另一方面补齐整个 Stage 2 的 `pytest` 自动化测试套件，并在实测中顺手揪出了一个关于 FastAPI `StreamingResponse` 与 `yield` 依赖释放时机的生产级隐蔽真 Bug。

---

## 1. 零改表按用户每日配额守卫

因为每次真实模型调用（无论成功 `ok` 还是失败 `error`）都会落一条流水到 `llm_call_logs`，直接按 **`user_id` + 当天 UTC 零点**统计条数就能实现按用户配额拦截，无需新增表或迁移。

### 1.1 先看 3 组具体输入 → 输出样例（假设 `daily_limit = 2`）

| 场景 | `llm_call_logs` 里该用户今日记录数 | `daily_limit` | 预期行为 |
|---|---:|---:|---|
| **A. 昨天 10 条 + 今天 1 条** | `1`（昨天的不计入） | `2` | 放行，返回今日已用数 `1` |
| **B. 今天已用 2 条（1 ok + 1 error）** | `2`（成功失败都计入防刷） | `2` | `2 >= 2`，抛 `DailyQuotaExceededError` |
| **C. 另一个用户今天 0 条** | `0`（严格按 `user_id` 隔离） | `2` | 互不影响，放行返回 `0` |

### 1.2 校验顺序铁律：放 `404` 之后、调模型之前

- **放在资源归属 `404` 校验之后**：避免越权探测他人不存在的资源时提前暴露配额状态，依然统一返 `404`；
- **放在调用上游模型（及启动 `StreamingResponse` 推流）之前**：保证超限请求零上游调用、零额外扣费、零脏消息，且流式接口能返回标准 `429` JSON。

### 1.3 纯服务模块：`app/services/quota.py`

与 `app/services/context.py` 保持一致的解耦风格：不依赖 FastAPI 的 `HTTPException`，超限时抛自定义异常 `DailyQuotaExceededError`（完整代码见 [app/services/quota.py](../app/services/quota.py)）：

```python
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import LlmCallLog

DEFAULT_DAILY_LLM_CALL_LIMIT = 50  # 默认一天内调用模型的次数


class DailyQuotaExceededError(RuntimeError):
    pass


def check_daily_llm_quota(
    db: Session,
    user_id: str,
    daily_limit: int = DEFAULT_DAILY_LLM_CALL_LIMIT,
) -> int:
    """检查用户今日（UTC）LLM 调用次数是否达上限，超限抛 DailyQuotaExceededError，未超返回今日已用次数。"""
    # 当天 UTC 零点
    today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    # 按用户查询当日使用模型的次数
    today_llm_used = (
        db.scalar(
            select(func.count(LlmCallLog.id))
            .select_from(LlmCallLog)
            .where(LlmCallLog.user_id == user_id, LlmCallLog.created_at >= today_start)
        )
        or 0
    )
    # 大于等于 默认一天内调用模型的次数 抛出错误
    if today_llm_used >= daily_limit:
        raise DailyQuotaExceededError("今日 AI 调用次数已达上限")

    return today_llm_used
```

### 1.4 接入 3 个调用外部 LLM 的接口（增量节选）

在 [app/routers/chat.py](../app/routers/chat.py)（同步与流式发消息）和 [app/routers/notes.py](../app/routers/notes.py)（读书笔记结构化提取）三个接口的 `404` 校验之后，统一接入同一段拦截逻辑：

```python
# 检查当前用户在当日的配额使用情况（放在 404 校验之后、调模型之前）
try:
    check_daily_llm_quota(db=db, user_id=current_user.id)
except DailyQuotaExceededError as exc:
    # 将服务层领域异常显式翻译为 HTTP 429，零上游调用、零额外账单
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=str(exc),
    )
```

---

## 2. Stage 2 自动化测试设计：零费用假桩 + 流式 `SessionLocal` 隔离

Stage 2 的回归测试拆为两份文件（全部通过 `monkeypatch` 替换上游模型调用，零外部网络费用且秒级跑完）：

- [tests/test_llm_services.py](../tests/test_llm_services.py)：纯单元测试，覆盖 `Context Budget` 估算/裁剪/防孤儿、永久与瞬时故障分类、`Retry-After` 与指数退避抖动、同步/流式故障桩重试边界，以及 Prompt 版本化校验；
- [tests/test_chat_and_extract.py](../tests/test_chat_and_extract.py)：端到端接口与数据库测试，覆盖认证 `401`、会话 CRUD 与越权 `404`、同步多轮与 `422` 门口拦截、多轮 Tool Calling 与跨用户强隔离/4 轮硬熔断、SSE 流式正常/报错/空正文/中途删会话留账、结构化提取重试闭环与每日配额 `429`。

### 流式接口测试怎么避免污染测试库？

`conftest.py` 里的 `client` 夹具只替换了路由依赖 `get_db`，但流式接口的 `event_generator()` 结尾是直接调用 `with SessionLocal() as write_db:` 落库的。

如果不处理，测试时 `SessionLocal()` 会**绕过外层回滚事务**，既看不见外层事务里刚建好的测试会话，还会把脏数据真写进 `memory_v2_test`。

解法是在流式用例里把 `chat` 模块引用的 `SessionLocal` 同样 `monkeypatch` 成绑定在 `db_connection` 上的 `SAVEPOINT` 会话工厂：

```python
@pytest.fixture
def patch_stream_session_local(db_connection, monkeypatch):
    """让流式接口内部的 SessionLocal 也绑定在测试外层事务的 SAVEPOINT 上，确保可见且可回滚。"""

    def make_test_session():
        # 每次 with SessionLocal() 都从同一条测试连接 db_connection 上开 SAVEPOINT，用例结束由外层统一回滚
        return Session(
            bind=db_connection,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        )

    # 替换 chat 路由模块内部引用的 SessionLocal，避免流式落库绕过测试事务写脏测试库
    monkeypatch.setattr(chat_router, "SessionLocal", make_test_session)
```

---

## 3. 实战踩坑详析

### 3.1 `StreamingResponse` 下 `get_db` 要等推流彻底结束才退出（生产真 Bug！）

**现象**：用上面的 `patch_stream_session_local` 跑流式成功测试时，SSE 明明收到了 `delta` 和 `done` 事件，紧接着 `GET /messages` 却查出了空列表 `[]`！

用最小脚本实测当前 FastAPI 版本里 `yield` 依赖与 `StreamingResponse` 的真实生命周期顺序，得到铁证：

```text
dep_enter (进入 get_db) -> route_body (前段查库) -> gen_start (开始推流) -> gen_end (推流结束) -> dep_exit (get_db 才关闭!)
```

**逐步看清测试里那 5 步嵌套 SAVEPOINT 怎么把消息冲掉的**：
1. 路由前段用外层 `db` 查 `session` 和 `history` → 在 `db_connection` 上开启了 **`SAVEPOINT 1`**（只读查询，没有 `commit`）；
2. 路由直接 `return StreamingResponse(event_generator())` → 外层 `db` **并未关闭**，`SAVEPOINT 1` 依然开着；
3. 流结束时，`event_generator()` 里 `with SessionLocal() as write_db:` 在同一条连接上开启嵌套的 **`SAVEPOINT 2`**，写入消息并 `write_db.commit()`（数据合并进 `SAVEPOINT 1`）；
4. `event_generator()` 发出 `done` 帧结束；
5. 直到此时 `get_db` 才执行 `dep_exit` 退出 `with Session(...) as db:` → 因为外层 `db` 没提交过，自动执行 `ROLLBACK TO SAVEPOINT 1`，顺手把嵌套在里面的 `write_db` 提交全部回滚抹掉了！

**同样也是严重的生产环境 Bug**：在生产环境里，不手动提前关闭 `db`，推流那十几秒里外层 `db` 其实一直攥着连接池里的连接并挂着只读事务（`idle in transaction`），压根没做到“推流中零占连接”！

```python
# ❌ 提取完基础值后直接定义生成器并返回，外层 db 会一直拖到推流结束才关闭
user_id = current_user.id

async def event_generator() -> AsyncIterator[str]:
    ...

# ✅ 在进入生成器前显式 db.close()：立刻结束前段只读事务并归还连接池（后续 get_db 再 close 幂等安全）
user_id = current_user.id

# 显式提前结束前段只读事务并归还连接池，避免 FastAPI 等推流结束才释放 get_db 导致长占连接
db.close()

async def event_generator() -> AsyncIterator[str]:
    ...
```

### 3.2 路由层裸调 `check_daily_llm_quota` 忘记捕获自定义异常

**现象**：初版在 3 个路由里直接写了 `check_daily_llm_quota(db=db, user_id=current_user.id)` 而未加 `try ... except`。

```python
# ❌ 超限时抛出未捕获的 DailyQuotaExceededError，FastAPI 会直接返回 500 内部错误
check_daily_llm_quota(db=db, user_id=current_user.id)

# ✅ 捕获并显式转换为标准 HTTP 429 Too Many Requests
try:
    check_daily_llm_quota(db=db, user_id=current_user.id)
except DailyQuotaExceededError as exc:
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=str(exc),
    )
```

**根因**：服务层保持与 HTTP 解耦（只抛领域异常）时，路由层必须负责把每种领域异常显式翻译为对应 HTTP 状态码（如 `ContextBudgetExceededError -> 422`、`DailyQuotaExceededError -> 429`），否则都会退化成 `500`。

---

## 4. 30 秒速查 Q&A

### Q1：为什么按用户日配额可以直接查 `llm_call_logs` 而不用新建配额表？

`llm_call_logs` 已持久化每笔真实调用的 `user_id` 与 `created_at`（成功失败全记），按当天 UTC 零点统计条数即可在零改表前提下完成防刷拦截。

### Q2：配额校验应该放在资源 `404` 校验之前还是之后？

必须放在 `404` 校验之后、调模型/推流之前：既不向越权探测暴露配额状态，又能把本人超限请求拦在调模型之前（零额外费用）。

### Q3：为什么流式接口前段查完库，必须在返回 `StreamingResponse` 之前手动调用 `db.close()`？

FastAPI 的 `yield` 依赖 `get_db` 要等到 `StreamingResponse` 彻底推完才退出；不手动 `db.close()` 会在整个推流期间白占连接池连接，并在单连接 `SAVEPOINT` 测试里因外层回滚抹掉流内提交。

### Q4：测试里 `override_get_db` 已经包了回滚事务，为什么测 SSE 流式还会漏脏数据或查不到会话？

因为流式生成器内部自己调了 `SessionLocal()`，绕过了 `get_db` 依赖；测试时必须同步 `monkeypatch` 模块里的 `SessionLocal`，让它也绑在 `db_connection` 的 `SAVEPOINT` 上。
