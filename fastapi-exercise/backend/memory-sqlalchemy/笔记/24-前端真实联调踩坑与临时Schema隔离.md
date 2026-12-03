# Memory v2 · 24：前端真实联调踩坑与临时 Schema 隔离

最近更新：2026-12-03

后端单元测试全绿，不代表真实浏览器走通。把 Memory v2 接入 [演示前端](../../../frontend/README.md) 跑真实端到端联调时，撞上了两个只在真实环境才会暴露的坑，同时也引入了一种不污染开发库与测试库的**临时 Schema 隔离**做法。

---

## 1. 联调坑 1：Alembic 把 URL 里的 `%` 当成了配置插值

在用临时 Schema 跑迁移时，PostgreSQL 连接串的查询参数里需要带上 `options=-csearch_path=browser_step8_...`，经过 URL 编码后等号会变成 `%3D`。

把这个 URL 交给 `alembic/env.py` 时，还没连库就报错了——因为 Alembic 底层使用 Python 标准库 `ConfigParser`，它会把 `%` 识别成配置插值语法（如 `%(here)s`），遇到 `%3D` 直接报插值格式错误。

### 修复方式（[alembic/env.py](../alembic/env.py)）

```python
# ❌ 初版写法：URL 中一旦出现 % 编码（例如查询参数 %3D 或密码中的百分号），ConfigParser 直接报错
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# ✅ 修正写法：把单 % 转义成 %% 交给 ConfigParser，读取时会自动还原为原始单 %
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
```

同时在 [tests/test_alembic.py](../tests/test_alembic.py) 补了一条不碰数据库的离线迁移测试（`alembic upgrade head --sql`），永久防止以后误删这句转义。

---

## 2. 联调坑 2：前端日期输入框按回车误提交表单

在浏览器里打开新建/编辑书架弹窗，在 Ant Design 的 `DatePicker` 输入完开始日期后按一下 `Enter` 想确认日期，浏览器会直接把整个表单提前提交出去（此时结束日期还没来得及填）。

### 修复方式（[EntryForm.tsx](../../../frontend/src/components/EntryForm.tsx)）

在日期选择框上拦截 `Enter` 键的默认表单提交行为：

```tsx
function preventDateSubmit(event: KeyboardEvent<HTMLElement>) {
  // 回车只确认日期，避免浏览器顺带提交尚未填完的表单。
  if (event.key === "Enter") event.preventDefault();
}
```

然后分别挂到开始日期和结束日期两个 `DatePicker` 的 `onKeyDown={preventDateSubmit}` 上。

---

## 3. 浏览器联调的数据隔离：PostgreSQL 临时 Schema

单元测试里可以用“外层事务 + `SAVEPOINT`”回滚，但**真实浏览器联调行不通**——因为浏览器发的请求落在独立运行的 Uvicorn 后端进程里，后端每个请求都真的向 PostgreSQL 发 `COMMIT`，测试脚本没法在外层把它回滚掉。

为了既跑真实的 Uvicorn + 浏览器，又**绝不污染开发库 `memory_v2` 和测试库 `memory_v2_test` 的 `public` 表**，[verify_v2.py](../../../frontend/scripts/verify_v2.py) 用了 PostgreSQL 的 Schema 隔离：

1. 先核对 `TEST_DATABASE_URL` 确实指向 `memory_v2_test`，且 8001 / 8002 / 5173 端口空闲；
2. 在 `memory_v2_test` 里动态新建一个随机临时 Schema：`CREATE SCHEMA "browser_step8_<uuid>"`；
3. 给本次子进程的 `DATABASE_URL` 附带查询参数 `options=-csearch_path=<临时schema>`，并在该 Schema 里跑一遍 `alembic upgrade head` 建好一套全新空表；
4. 拉起独立的后端和前端进程，用 Playwright 驱动真实 Chromium 跑完注册、登录、书架 CRUD、评分日期清空、标签关联、分页筛选与 401 退出；
5. 无论通过还是失败，都在 `finally` 里关闭子进程并执行 `DROP SCHEMA "browser_step8_<uuid>" CASCADE`，彻底清理现场。

在项目根目录按需执行端到端联调脚本：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy
uv run --with playwright==1.65.2 python -m playwright install chromium
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```
