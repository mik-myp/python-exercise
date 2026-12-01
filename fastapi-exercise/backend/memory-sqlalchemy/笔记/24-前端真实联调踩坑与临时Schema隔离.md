# Memory v2 · 24：前端真实联调踩坑与临时 Schema 隔离

最近更新：2026-12-01

单元测试全绿不代表真实浏览器走通。这一篇记录把 Memory v2 后端接入 [演示前端](../../../frontend/README.md) 真实联调时撞到的两个真实问题，以及**如何用 PostgreSQL 临时 Schema 在不污染开发库与测试库的前提下，做可重复的端到端浏览器验证**。

| 主题 | 核心解法 |
|---|---|
| 坑 1：Alembic 读取含 `%` 编码的 URL 报错 | 在 `alembic/env.py` 把 `%` 转义成 `%%`，补离线迁移回归测试 |
| 坑 2：前端日期输入框按回车误提交表单 | 在 `EntryForm.tsx` 拦截日期框的 `Enter` 默认提交事件 |
| 浏览器端到端数据隔离 | 在 `memory_v2_test` 动态建临时 Schema，靠 `search_path` 隔离并在 `finally` 彻底删除 |

---

## 1. 联调坑 1：Alembic 把 URL 里的 `%` 当成了配置插值

在用临时 Schema 跑迁移时，PostgreSQL 连接字符串需要在查询参数里带上 `options=-csearch_path=browser_step8_...`。经过 URL 编码后，等号会变成 `%3D`。

把这个 URL 传给 `alembic/env.py` 时，迁移还没连上数据库就直接炸了——因为 Alembic 底层用的是 Python 标准库 `ConfigParser`，它会把 `%` 识别成配置插值语法（如 `%(here)s`），遇到 `%3D` 直接报插值格式错误。

### 修复对照（[alembic/env.py](../alembic/env.py)）

```python
# ❌ 初版写法：URL 里一旦出现 %（例如查询参数编码 %3D，或数据库密码含百分号编码），ConfigParser 直接报错
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# ✅ 修正写法：把每个 % 转义为 %% 交给 ConfigParser，读出时会自动还原回原始单 %
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
```

### 用离线迁移补一条永久回归测试（[tests/test_alembic.py](../tests/test_alembic.py)）

为了确保以后没人把 `.replace("%", "%%")` 误删掉，补一条不碰数据库的离线迁移测试：

```python
def test_percent_encoded_database_url_in_offline_migration():
    """带 % 编码查询参数的 URL 在离线迁移（--sql）下不应触发 ConfigParser 插值报错。"""
    # 1. 给测试库 URL 加上 options=-csearch_path=public，构造包含 %3D 的真实连接串
    url = make_url(os.environ["TEST_DATABASE_URL"]).update_query_dict(
        {"options": "-csearch_path=public"}
    )
    raw_url = url.render_as_string(hide_password=False)
    assert "%" in raw_url

    # 2. 用离线模式生成建表 SQL（不连接、不修改数据库），验证 env.py 已转义百分号
    project_root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=project_root,
        env={**os.environ, "DATABASE_URL": raw_url},
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert "CREATE TABLE bookshelf_entries" in result.stdout
```

加上 `--sql` 后，Alembic 只加载 `env.py` 并把迁移脚本编译成 SQL 文本输出到标准输出，完全不会连接或修改任何数据库，跑起来既快又安全。

---

## 2. 联调坑 2：前端日期框按回车提前提交整个表单

在浏览器编辑书架记录时，先在“开始日期”框里输入日期并按下回车确认，预期是收起日期面板继续填“结束日期”；实际却直接触发了 `<form>` 默认提交，表单还没填完就保存关闭了。

### 修复对照（[EntryForm.tsx](../../../frontend/src/components/EntryForm.tsx)）

```tsx
// ❌ 修正前：DatePicker 在 Form 内部，按回车会冒泡触发表单默认 submit
<DatePicker className="w-full" placeholder="选择日期" />
```

```tsx
// ✅ 修正后：在键盘事件里拦住 Enter 的表单默认提交，让保存只由保存按钮触发
function preventDateSubmit(event: KeyboardEvent<HTMLElement>) {
  // 回车只确认日期，避免浏览器顺带提交尚未填完的表单。
  if (event.key === "Enter") event.preventDefault();
}

<DatePicker
  className="w-full"
  placeholder="选择日期"
  onKeyDown={preventDateSubmit}
/>
```

`event.preventDefault()` 阻止的是浏览器对 `<form>` 内输入框按回车的默认提交行为，不影响 Ant Design 日期组件本身确认日期，随后填完结束日期点击保存按钮时再一次性发出 `PATCH` 请求。

---

## 3. 为什么浏览器联调不能复用 `pytest` 的 `SAVEPOINT` 回滚？

两套测试的进程边界完全不同：

| 维度 | `pytest` 接口测试 | 真实浏览器端到端联调 |
|---|---|---|
| 运行进程 | 测试代码与 FastAPI 同在一个 Python 进程 | 浏览器、前端 Vite、v1 后端、v2 后端分属独立进程 |
| 数据库提交 | 测试在外层包住事务，路由 `commit()` 只释放 `SAVEPOINT` | 后端进程走真实网络请求，每次写入都是真正的 `COMMIT` |
| 隔离手段 | 函数结束 `outer_transaction.rollback()` | 在 `memory_v2_test` 里建独立临时 Schema，结束整库级删除 |

跨进程的情况下，测试脚本没法把后端连接包进外层事务。如果直接往开发库写，会污染保留数据；直接往测试库 `public` 写，又得手动逐表清理，容易漏清。

---

## 4. 用 PostgreSQL 临时 Schema 隔离端到端联调（[verify_v2.py](../../../frontend/scripts/verify_v2.py)）

PostgreSQL 允许在**同一个数据库**里创建多个独立的 **Schema（命名空间）**，默认用的是 `public`。只要给后端连接的 `search_path` 指定一个随机名字的新 Schema，所有迁移建表和业务读写都会落在那个“临时房间”里，丝毫不碰 `public` 下的原表。

整条隔离生命周期分 4 步：

```text
1. 启动前守卫：校验 8001 / 8002 / 5173 端口空闲，且目标必须是 memory_v2_test
2. 建房间并建表：CREATE SCHEMA "browser_step8_<uuid>" → 带 search_path 跑 alembic upgrade head
3. 拉起三服务联调：用独立临时 SECRET_KEY 启动 v1、v2 后端与前端，Chromium 走完真实交互
4. 无论成败清理现场：finally 先杀掉三个子进程释放连接，再 DROP SCHEMA ... CASCADE
```

### 核心隔离代码拆解

```python
# 1. 创建本次联调专属的随机 Schema
schema = f"browser_step8_{uuid4().hex}"
with engine.begin() as connection:
    assert connection.scalar(text("SELECT current_database()")) == "memory_v2_test"
    connection.execute(text(f'CREATE SCHEMA "{schema}"'))

# 2. 通过 PostgreSQL 连接参数 options 把新进程的默认 search_path 指到临时 Schema
isolated_url = url.update_query_dict(
    {"options": f"-csearch_path={schema}"}
).render_as_string(hide_password=False)

env = {
    **os.environ,
    "DATABASE_URL": isolated_url,
    "DATABASE_ECHO": "false",
    "SECRET_KEY": secrets.token_urlsafe(48),
    "CORS_ORIGINS": "http://localhost:5173",
    "VITE_V2_API_URL": "http://127.0.0.1:8002/api/v2",
    "VITE_V1_API_URL": "http://127.0.0.1:8001/api/v1",
}
```

### 为什么 `finally` 里必须先停服务再 `DROP SCHEMA`？

如果后端进程还连着数据库、甚至有连接正持有这个 Schema 里表的锁，直接删 Schema 可能会被阻塞。正确清理顺序是先关停子进程、释放脚本自己的临时 `isolated_engine`，最后再执行 `DROP SCHEMA ... CASCADE` 并查 `pg_namespace` 确认已不存在：

```python
# 1. 先停服务进程并释放脚本自己的连接池
for process in reversed(processes):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()

if isolated_engine is not None:
    isolated_engine.dispose()

# 2. 删除本次专属 Schema，并查 pg_namespace 系统表确认已彻底清除
with engine.begin() as connection:
    connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    still_exists = connection.scalar(
        text("SELECT EXISTS (SELECT FROM pg_namespace WHERE nspname = :schema)"),
        {"schema": schema},
    )
    assert not still_exists
```

### 如何测试“真实的 401 登录失效”而不是前端伪造？

很多端到端脚本会用浏览器拦截器假装返回一个 `401`，但这测不到真实后端。有了 `isolated_engine` 之后，脚本直接在临时 Schema 的 `users` 表里删掉当前测试用户，再让页面去点开书架详情：

- 后端拿到合法签名但查不到用户的 JWT，真实返回 `401` + `WWW-Authenticate: Bearer`；
- 前端收到真实 `401` 后，只清除 `v2 / 真实接口` 的登录态，而 `v2 / Mock` 与 `v1 / 真实接口` 的会话完全不受影响。

> **两个安全细节**：临时 Schema 隔离依然建立在 `memory_v2_test` 上，绝不碰开发库；另外脚本会用 `socket.bind` 提前检查 `8001`、`8002`、`5173` 端口必须空闲，防止脚本误连到你正在开的开发服务。

---

## 5. 日常开发、测试与端到端联调命令

以下命令都在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录运行：

### 运行全部后端 `pytest` 回归

```bash
# 前提：已按笔记 19 给 memory_v2_test 应用过最新迁移
uv run pytest -q
```

### 启动本地开发后端（连开发库 `memory_v2`）

```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

### 跑一次完整端到端浏览器联调

```bash
# 首次运行需安装一次 Chromium（运行前确保 8001、8002、5173 端口空闲）
uv run --with playwright==1.65.2 python -m playwright install chromium
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```

脚本运行产出的截图、服务日志与脱敏请求摘要会写到系统临时目录并在终端打印路径，不向仓库写入临时文件。
