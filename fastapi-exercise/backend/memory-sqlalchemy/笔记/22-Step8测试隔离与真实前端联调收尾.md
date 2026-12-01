# Memory v2 · 22：Step 8 测试隔离与真实前端联调收尾

最近更新：2026-12-01

Step 8a 与 Step 8b 已完成。学习者本次明确授权 AI 直接实现剩余测试、轻量整理与前端联调，因此这里记录工程结果，不把这些内容计作学习者独立手写或已经掌握。

## 速览

| 项目 | 实际结果 |
|---|---|
| 后端回归 | `112 passed`，真实 PostgreSQL 测试库 |
| 业务接口 | 原有 15 个接口保留，认证、标签、书架拆为 3 个路由模块 |
| 跨域配置 | 明确允许两个本地前端源、JSON 与 Bearer 请求头 |
| 前端验证 | `check`、类型检查与构建通过，Chromium 真实联调通过 |
| 数据清理 | pytest 外层回滚；浏览器临时 schema 在结束时删除 |
| 下一步 | Step 9 的 `reading_notes` 增量迁移与 CRUD，尚未开始 |

## 1. 从单请求回滚演进到整个测试隔离

笔记 21 的初版在一次请求内开启并回滚外层事务。这能验证“注册确实写入，又能撤销”，但请求一结束用户就没了，后面的登录请求无法复用这个用户。

正式业务测试需要跨多个请求保留状态：

```text
测试函数开始：Connection.begin()
    注册请求：Session → SAVEPOINT → commit 释放保存点
    登录请求：新 Session → 查到刚才注册的用户
    写书架、打标签、查询：各用新的 Session
测试函数结束：外层事务 rollback，撤销本次全部写入
```

[`tests/conftest.py`](../tests/conftest.py) 的 `db_connection` fixture 持有整条测试的连接和事务；`client` fixture 只替换 `get_db`，路由仍正常执行原来的 `commit()` 与 `rollback()`。

请求依赖的核心写法如下，变量由 fixture 准备：

```python
def override_get_db():
    """用 SAVEPOINT 承接路由提交，保留测试持有的外层事务。"""
    with lock, Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as db:
        yield db
```

这里的 `lock` 是普通 `threading.Lock`。请求各自持有 Session，测试主线程只在请求返回后使用 Connection；不能在请求未结束时一边查库一边继续操作同一连接。

> **当前 fixture 只用于串行 TestClient 请求，不用于并发压测或多进程并行测试。** Connection 的跨线程交接依赖同步，不等于允许并发共享。

## 2. 连接地址与回滚要分别验证

`conftest.py` 首先读取 `TEST_DATABASE_URL`，校验 PostgreSQL 与库名 `memory_v2_test`。随后在首次导入应用前设置本进程的 `DATABASE_URL`，避免 Engine 保留开发库配置。

测试请求仍必须通过替代依赖使用独立测试连接。应用自己的 Engine 安装了连接拦截器：哪条路由漏接替代依赖，就立即失败，不能静默改用应用连接池。

整套测试开始与结束时，fixture 以只读方式读取实际库名、Alembic 迁移头及五张业务表的内容摘要。最终核对前后相同，而不只是看“调用过 rollback”。

[`test_register_transaction.py`](../tests/test_register_transaction.py) 另外明确检查三种可见性：

| 时刻 | 查询连接 | 结果 |
|---|---|---|
| 接口提交后，外层未回滚 | 同一连接 | 查得到用户 |
| 外层事务仍未提交 | 另一连接 | 查不到用户 |
| 外层回滚后 | 新连接 | 查不到用户 |

这组测试证明路由的 `commit()` 确实执行了，但没有越过测试拥有的外层事务。

## 3. 回归范围

| 测试文件 | 覆盖的边界 |
|---|---|
| `test_auth.py` | 密码原样哈希、公开响应、重名及唯一竞态分支、统一登录失败、JWT 声明与签名、已删用户、422 脱敏 |
| `test_tags.py` | CRUD、同名幂等、冲突回滚、稳定排序、跨用户隔离、删除级联 |
| `test_entries.py` | 共享书目、重复添加、详情和删除、严格评分、日期合并、显式清空、更新时间、标签双归属 |
| `test_listing.py` | 分页、越界页 total、时间及 ID 排序、大小写与字面搜索、组合筛选、恒定查询次数 |
| `test_database_constraints.py` | 真实 CHECK 与外键失败、Session 失败态、显式回滚后继续提交 |
| `test_http_contract.py` | 全部私有接口认证、未知查询参数、CORS 预检及错误响应 |
| `test_alembic.py` | 百分号编码 URL 的离线迁移配置回归，不写数据库 |

原先亲手完成的健康检查、独立测试库连接、只读依赖替换用例也保留在测试集中。

列表查询次数测试把页大小从 1 增加到 100，样本实际返回 1 条与 4 条记录，两次都只执行 4 条 SELECT：当前用户、total、本页记录、批量标签。它针对的是 N+1 回归，不是数据库性能压测。

在后端目录运行：

```bash
uv run pytest -q
```

前提是测试库已应用现有 Alembic 迁移。fixture 校验迁移头，不在每次测试时重建现有库；测试库迁移流程仍见笔记 19。

## 4. 轻量整理与跨域

`app/main.py` 现在只保留应用创建、CORS、422 错误适配、健康检查与路由挂载。

认证及当前用户放在 `app/routers/auth.py`，标签放在 `tags.py`，书架及标签关联放在 `entries.py`。本次核对了原有 16 个处理函数的参数与函数体，搬迁未改业务实现，也没有为了分层而增加空壳 service。

`app/config.py` 统一加载 `.env`，已设置的进程环境变量优先。`db.py` 与 `security.py` 从这里读取配置；JWT 密钥仍由认证模块检查，迁移不必为使用数据库而依赖认证密钥。

| 配置 | 默认与用途 |
|---|---|
| `DATABASE_ECHO` | 默认 `false`；设为 `true` 才开启 SQL 日志，日常不输出 SQL 参数 |
| `CORS_ORIGINS` | 逗号分隔，默认允许 `http://localhost:5173` 与 `http://127.0.0.1:5173` |

前端直接用 Bearer 请求头认证，本轮未引入 Cookie 登录。CORS 允许业务使用的 5 种方法，以及 `Authorization`、`Content-Type` 请求头；另暴露 `WWW-Authenticate` 响应头。

> **CORS 判断的是浏览器页面的源。** `localhost:5173` 与 `127.0.0.1:5173` 是不同的源；前端若自动换到 5174，后端不会自动把它加入允许列表。

## 5. 联调中实际发现并修复的问题

### Alembic 把 URL 编码当成配置插值

临时 schema 通过连接 URL 的 `options` 设置 `search_path`。URL 编码产生了 `%3D`，原先直接传给 `ConfigParser` 会触发插值错误。

`alembic/env.py` 现在先把 `%` 转成 `%%` 再传给 `set_main_option()`。配置读取后仍得到正确的原始 URL；这同样适用于密码等位置的百分号编码。

本次没有改首版迁移文件，也没有创建新的迁移版本。临时 schema 正常执行原有 `9dfa25c224fa` 迁移，创建五张业务表和版本表。

### 日期框回车提前提交整个表单

浏览器中先填写开始日期并按回车，表单会直接保存并关闭，导致结束日期尚未填入。`EntryForm.tsx` 现在阻止日期框回车触发浏览器默认表单提交，日期仍正常确认，保存由保存按钮完成。

浏览器脚本会逐个输入两端日期并按回车，再点击保存；同时核对 PATCH 正文只含变更字段。评分与日期的清空使用组件提供的清除按钮，最终请求明确携带 `null`。

## 6. 真实浏览器如何隔离数据

[`frontend/scripts/verify_v2.py`](../../../frontend/scripts/verify_v2.py) 是可重复执行的联调脚本，不增加前端测试框架。

它先检查 8001、8002、5173 端口空闲，再确认测试库目标；随后创建唯一的 `browser_step8_...` schema，在里面应用现有迁移，并核对真实库名、当前 schema 与六张表。

脚本为 v1、v2 生成不同的临时签名密钥，启动两个真实后端和前端。v1 只使用临时进程内存，v2 的正常提交全部留在临时 schema；结束时先关闭服务，再删除该 schema 并确认已不存在。

在后端目录准备一次 Chromium：

```bash
uv run --with playwright==1.65.2 python -m playwright install chromium
```

然后执行：

```bash
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```

脚本保留以下验证：真实注册与 409、登录、书架 CRUD、评分日期更新和清空、标签增改删及关联解除、分页和组合筛选、四种会话切换、两版令牌互拒、退出与刷新后的状态，以及 390px 宽度下没有页面横向溢出。

最后在临时 schema 删除本次测试用户，再由页面发起详情查询，实际获得 401。页面只清除 v2/real 凭证，v2/mock 与 v1/real 登录仍保留；不是用前端伪造 401 响应验收。

截图、服务日志和不含正文与凭证的请求摘要写入系统临时目录，路径由命令输出。MSW 对真实地址只做 bypass；真实写入与数据库清理均有后端实测，不能用 mock 示例书架替代这一过程。

## 7. 本次验收与进度边界

2026-12-01 实测后端 `112 passed`；前端 `pnpm run check` 与 `pnpm run build` 通过。构建仍有原先存在的包体积提示，本轮未做性能拆包。

Chromium 一轮完整验证通过，记录了 61 次 v2 页面请求；无未捕获页面异常和 CORS 控制台错误。桌面与移动端截图已检查。

最终只读核对：开发库五张业务表和版本表的内容摘要与开始前完全一致；测试库 public 的五张业务表仍为 0 行，`browser_step8_...` 临时 schema 剩余 0 个，三个验证服务均已退出。

Stage 1 还剩 Step 9：保留已有数据新增 `reading_notes`，完成 Alembic 增量迁移与 CRUD。本次没有提前创建该模型、迁移或接口，也不据本次自动化结果推断学习者已经独立掌握这些工程实现。

## 官方资料

- [SQLAlchemy：外部事务测试配方](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)
- [pytest：yield fixture 与清理](https://docs.pytest.org/en/stable/how-to/fixtures.html#teardown-cleanup-aka-fixture-finalization)
- [FastAPI：CORS](https://fastapi.tiangolo.com/tutorial/cors/)
- [Alembic：配置文件中的百分号转义](https://alembic.sqlalchemy.org/en/latest/tutorial.html#escaping-characters-in-ini-files)
