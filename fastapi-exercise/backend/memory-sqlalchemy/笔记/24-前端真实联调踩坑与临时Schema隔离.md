# Memory v2 · 24：前端真实联调踩坑与临时 Schema 隔离

最近更新：2026-12-09

后端单元测试全绿，不代表真实浏览器走通。把 Memory v2 接入 [演示前端](../../../frontend/README.md) 跑真实端到端联调时，撞上了两个只在真实环境才会暴露的坑，同时也引入了一种不污染开发库与测试库的**临时 Schema 隔离**做法。

---

## 1. 联调坑 1：Alembic 把 URL 里的 `%` 当成了配置插值

在用临时 Schema 跑迁移时，PostgreSQL 连接串的查询参数里需要带上 `options=-csearch_path=browser_step8_...`，经过 URL 编码后等号会变成 `%3D`。

拿这条真实的编码连接串走一遍，就能看清为什么还没连库就炸了：

```text
原始连接串：...memory_v2_test?options=-csearch_path%3Dbrowser_step8_abc
  ──▶ 交给 Alembic 的 ConfigParser（Python 标准库）
  ──▶ ConfigParser 把 % 当成配置变量插值语法（类似 %(here)s）
  ──▶ 遇到 "%3D" 既不是 %(name)s 也不是 %% ──▶ 当场报 ValueError: invalid interpolation syntax
```

哪怕不用临时 Schema，只要生产环境数据库密码里带了一个百分号 `%`（URL 编码后变成 `%25`），同样会踩中这个坑。

### 修复方式（[alembic/env.py](../alembic/env.py)）

```python
# ❌ 初版写法：URL 中一旦出现 % 编码（例如查询参数 %3D 或密码中的 %25），ConfigParser 直接报错
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# ✅ 修正写法：写入前先把单 % 转义成 %%（例如 %3D -> %%3D），
#    ConfigParser 读取时会把 %% 自动还原为原始的单 %，最终交给 SQLAlchemy 的依然是正确的 %3D
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
```

同时在 [tests/test_alembic.py](../tests/test_alembic.py) 补了一条不碰数据库的离线迁移测试（`alembic upgrade head --sql`），永久防止以后误删这句转义。

---

## 2. 联调坑 2：前端日期输入框按回车误提交表单

在浏览器里打开新建/编辑书架弹窗，在 Ant Design 的 `DatePicker` 输入完开始日期后按一下 `Enter` 想确认日期，浏览器原生 `<form>` 会把这次回车当成“提交表单”，导致结束日期还没填完就被提前发了请求。

### 修复方式（[EntryForm.tsx](../../../frontend/src/components/EntryForm.tsx)）

在日期选择框的键盘事件里拦截 `Enter` 键的默认表单提交行为，并挂到开始日期与结束日期两个 `DatePicker` 上：

```tsx
function preventDateSubmit(event: KeyboardEvent<HTMLElement>) {
  // 1. 只拦截回车键的浏览器默认提交动作，不影响用户输入数字或用 Tab 切换焦点
  if (event.key === "Enter") event.preventDefault();
}
```

分别绑定 `onKeyDown={preventDateSubmit}` 后，按回车只会确认日期选择器本身，不再触发整张表单提交。

---

## 3. 浏览器联调的数据隔离：PostgreSQL 临时 Schema

单元测试里可以用“外层事务 + `SAVEPOINT`”回滚，但**真实浏览器联调行不通**——因为浏览器发的请求落在独立运行的 Uvicorn 后端进程里，后端每个请求都真的向 PostgreSQL 发 `COMMIT`，测试脚本没法在外层把它回滚掉。

PostgreSQL 的 `Schema` 可以直观理解成**同一个数据库里的独立命名空间（类似不同文件夹）**，默认所有表都在 `public` 下。只要换一个临时 Schema，就能彻底隔离数据：

```text
memory_v2_test 数据库
  ├── public schema               ◄── 留给常规 pytest 回归套件，联调全程不动它
  └── browser_step8_<uuid> schema ◄── 联调动态新建 + 跑迁移 + 跑真实浏览器，结束后 DROP CASCADE 清空
```

[verify_v2.py](../../../frontend/scripts/verify_v2.py) 的完整隔离流程分 5 步：

### 1. 环境与端口预检

先核对 `TEST_DATABASE_URL` 确实指向 `memory_v2_test`，且 8001 / 8002 / 5173 端口空闲，避免误连开发库或撞上已在运行的本地服务。

### 2. 动态创建随机临时 Schema

在 `memory_v2_test` 里执行 `CREATE SCHEMA "browser_step8_<uuid>"`，为本次端到端运行开辟一块独立空地。

### 3. 通过 `search_path` 跑迁移建表

给子进程的 `DATABASE_URL` 附带查询参数 `options=-csearch_path=<临时schema>`，并在该 Schema 里跑一遍 `alembic upgrade head`，建出一套全新空表。

### 4. 拉起真实前后端跑 Playwright

启动独立的 Uvicorn 后端和 Vite 前端进程，驱动真实 Chromium 走完注册、登录、书架 CRUD、评分日期清空、标签关联、分页筛选与 401 退出。

### 5. `finally` 彻底清理现场

无论通过还是失败，都在 `finally` 里停掉前后端子进程并执行 `DROP SCHEMA "browser_step8_<uuid>" CASCADE`，零残留收尾。

在项目根目录按需执行端到端联调脚本：

```bash
cd fastapi-exercise/backend/memory-sqlalchemy

# 1. 首次运行需安装 Playwright 对应的 Chromium 内核
uv run --with playwright==1.65.2 python -m playwright install chromium

# 2. 执行端到端联调脚本（自动建临时 Schema、启服务、跑浏览器、结束后销毁）
uv run --with playwright==1.65.2 python ../../frontend/scripts/verify_v2.py
```

---

## 4. 30 秒速查 Q&A

### Q1：为什么端到端浏览器联调不能继续用 `conftest.py` 里的 `SAVEPOINT` 回滚？

`SAVEPOINT` 要求测试脚本和被测应用共用同一条 Python 进程内的数据库连接；浏览器联调时后端是独立的 Uvicorn 进程，每次接口提交都会真实 `COMMIT`，只能靠临时 Schema 做隔离。

### Q2：Alembic 报 `ValueError: invalid interpolation syntax` 通常是什么原因？

`sqlalchemy.url` 里出现了未转义的单 `%`（常见于 URL 编码后的查询参数如 `%3D`，或者数据库密码里带特殊字符经过百分号编码）。在 `alembic/env.py` 里把 `DATABASE_URL.replace("%", "%%")` 传给 `config.set_main_option` 即可。

### Q3：PostgreSQL 的 `search_path` 是干嘛用的？

它决定了 SQL 里不写前缀的表名（如 `SELECT * FROM users`）默认去哪个 Schema 里找表；设成临时 Schema 后，业务代码和迁移脚本一行都不用改，就会全部落到临时 Schema 里。
