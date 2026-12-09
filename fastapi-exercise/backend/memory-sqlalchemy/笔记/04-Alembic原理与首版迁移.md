# Memory v2 · 04：Alembic 原理、初始化与首版迁移

最近更新：2026-11-30

5 张核心表已经写进 [app/models.py](../app/models.py)，但 PostgreSQL 里的 `memory_v2` 目前还是空库。这一篇先讲清为什么生产项目不能用 `create_all()`，再走完 Alembic 初始化、踩坑审阅、改造重生成到最终落库验证的完整闭环。

---

## 1. 为什么不能用 `Base.metadata.create_all(engine)`？

很多入门脚本会直接调用 `create_all()` 建表，但在真实项目里它很快会撞上三堵墙：

### 痛点一：只建新表，完全不管旧表改动

服务跑了一段时间、库里存了真实数据后，如果你给 `User` 加一列 `email` 或改一条约束，再跑 `create_all()`——它看到 `users` 表已存在，会**直接跳过，什么都不做**。

### 痛点二：删表重建等于删库

为了省事把旧表 `DROP` 掉再 `create_all()`，一旦库里有需要保留的数据（开发数据或生产数据），就会直接丢失。

### 痛点三：没有版本记录，无法回滚和对齐

团队协作或线上发布时，你既不知道数据库现在停在哪个版本，也没法在上线出问题时一键回滚到昨天的表结构。

### 把 Alembic 理解成“数据库表结构的 Git”

| Git（管代码演进） | Alembic（管表结构演进） |
|---|---|
| 每次 `commit` | `alembic/versions/` 里的每份迁移脚本（含 `revision` ID） |
| `parent commit` 指针 | 脚本里的 `down_revision`，串成有序版本链 |
| `.git/HEAD` | 数据库里的 `alembic_version` 表（记录当前版本号） |
| 往前 / 往回切提交 | `alembic upgrade`（升级）与 `alembic downgrade`（回滚） |

后面 Stage 1 末尾保数据新增 `reading_notes`、Stage 2 加聊天表、Stage 3 加向量表，全部靠增量迁移平滑演进，旧数据不受影响。

---

## 2. 初始化与接线

在 `fastapi-exercise/backend/memory-sqlalchemy/` 目录初始化：

```bash
uv run alembic init alembic
```

生成的两个核心位置：
- **[alembic.ini](../alembic.ini)**：静态配置（脚本目录、日志、`prepend_sys_path = .` 等）。
- **[alembic/env.py](../alembic/env.py)**：每次跑 `alembic` 命令真正执行的入口脚本；迁移文件存放在 `alembic/versions/`。

只需要改两处极简配置，把我们的数据库和模型接进去：

### ① 清空 [alembic.ini](../alembic.ini) 的 `sqlalchemy.url`

```ini
# alembic.ini 要提交进 Git，绝不把含密码的连接串写死在这里
sqlalchemy.url =
```

### ② 在 [alembic/env.py](../alembic/env.py) 注入连接串与元数据

```python
# 1. 必须显式导入 app.models！
#    Python 只有真正执行过 class User(Base): ...，表定义才会注册进 Base.metadata.tables
#    如果漏了这行，Alembic 会以为代码里 0 张表，生成空迁移甚至把线上旧表全删掉！
import app.models  # noqa: F401
from alembic import context
from app.db import DATABASE_URL, Base

config = context.config
...
# 2. 运行时动态注入 .env 里的数据库连接串（替代 alembic.ini 里留空的 sqlalchemy.url）
config.set_main_option("sqlalchemy.url", DATABASE_URL)
# 3. 把 ORM 元数据交给 Alembic，后续 --autogenerate 就拿它和真实库做 Diff 对比
target_metadata = Base.metadata
```

> **最容易踩的静默坑：漏写 `import app.models`**
> Python 只有真正执行了 `class User(Base): ...`，表定义才会挂到 `Base.metadata.tables` 上。如果 `env.py` 只导入了 `Base` 却没导 `app.models`，Alembic 会以为“代码里一张表都没有”，生成空迁移（甚至把旧表全生成成 `drop_table`）。

### ③ 只读验证接线

```bash
uv run alembic current
```

看到下面两行且无报错即接线成功：

```text
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
```

> **`Will assume transactional DDL`**：PostgreSQL 支持把建表/改表放进事务里。如果一次迁移包含 5 条语句、第 4 条失败，前 3 条会自动一起回滚，不会留下半成品（MySQL 的 DDL 会隐式提交，做不到这一点）。

---

## 3. 第一次 `--autogenerate`：亲眼踩到的坑

接好线后，生成第一份迁移草稿（**注意：先别急着跑 `upgrade`**）：

```bash
uv run alembic revision --autogenerate -m "init core tables"
```

### `--autogenerate` 在干什么？

它本质上是一次 **Diff 对比**：

```text
代码里的 Base.metadata（期望状态）  vs  PostgreSQL 真实表结构（当前现状）
                                 │
                                 ▼
                  把差值写成一份迁移草稿（alembic/versions/）
```

打开生成的初版草稿（当时版本 `e07a4317d9f9`），读一遍马上就能发现两个核心现象：

### 现象一：建表与删表顺序完全相反

```text
upgrade()   建表：books ─► users ─► bookshelf_entries ─► tags ─► entry_tags
downgrade() 删表：entry_tags ─► tags ─► bookshelf_entries ─► users ─► books
```

这是由**外键依赖顺序**决定的：必须先建父表再建子表；回滚时必须先删子表再删父表，否则 PostgreSQL 会直接报外键错误。

### 现象二：初版草稿冒出一堆“无名约束”

```python
# books 表：手写了复合唯一约束名，但主键依然没名字
sa.PrimaryKeyConstraint('id'),                                           # ❌ 没名字
sa.UniqueConstraint('title', 'author', name='uq_books_title_author')     # ✅ 有名字

# users 表：当初列上直接写 unique=True，结果连唯一约束都没名字
sa.PrimaryKeyConstraint('id'),                                           # ❌ 没名字
sa.UniqueConstraint('username')                                          # ❌ 没名字

# 外键同样全部没名字
sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),                    # ❌ 没名字
```

这就是为什么要死守一条铁律：**永远先逐行审阅 `--autogenerate` 草稿，绝不盲跑 `upgrade head`！**

### `--autogenerate` 的常见盲区

| 场景 | 自动生成的默认行为 | 正确处理 |
|---|---|---|
| 重命名列（`name` → `title`） | 误判成 `drop_column` + `add_column`（会丢数据！） | 手工改成 `op.alter_column(..., new_column_name=...)` |
| 修改 `CHECK` 表达式 | 默认不自动检测内容变更 | 手工写 `drop_constraint` + `create_check_constraint` |
| 细节改动（默认值 / 长度） | 部分细节默认不对比 | 审阅草稿，必要时手工补齐 |

---

## 4. 改造后重新生成并完成落库闭环

为了彻底解决上面踩到的无名约束问题，并补齐确定性排序规则 `collation="C"`，我们在 [第 05 篇](05-约束命名约定与确定性排序规则.md) 改造了 `app/db.py` 和 `app/models.py`。

因为初版草稿 `e07a4317d9f9` **既没落库也没推送共享**，可以直接删掉重生成（正式版 [9dfa25c224fa_init_core_tables.py](../alembic/versions/9dfa25c224fa_init_core_tables.py)）：

```bash
rm alembic/versions/e07a4317d9f9_init_core_tables.py
uv run alembic revision --autogenerate -m "init core tables"
```

> **红线**：只有**未落库且未推送**的本地草稿才能删掉重来。一旦执行过或推送给团队，永远不要改旧脚本，而是用新的 `alembic revision` 往前叠加。

审阅新脚本无误后，依次走完落库与验收四步：

### ① 正式建表并查库核对

```bash
uv run alembic upgrade head

docker compose exec postgres psql -U memory_v2_app -d memory_v2 \
  -c "\dt" \
  -c "SELECT * FROM alembic_version;" \
  -c "\d users"
```

确认 `\dt` 有 6 张表（5 张业务表 + `alembic_version`），`alembic_version` 记着 `9dfa25c224fa`，`\d users` 里能看到 `Collation: C` 和 `pk_users` / `uq_users_username`。

### ② 演练一次回滚再重升（确认 `downgrade` 可用）

```bash
uv run alembic downgrade base
uv run alembic current
uv run alembic upgrade head
uv run alembic current
```

### ③ 核对代码与数据库是否一致

```bash
uv run alembic check
# 期望输出：No new upgrade operations detected.
```

---

## 5. 常用 Alembic 命令速查

| 命令 | 作用 |
|---|---|
| `uv run alembic revision --autogenerate -m "描述"` | 对比模型与库现状，生成迁移草稿 |
| `uv run alembic upgrade head` | 升级到最新版本 |
| `uv run alembic downgrade -1` | 回滚最近 1 个版本 |
| `uv run alembic downgrade base` | 回滚全部迁移 |
| `uv run alembic current` | 查看当前库停在哪个版本（只读） |
| `uv run alembic history` | 查看完整迁移链（只读） |
| `uv run alembic check` | 检查是否还有未迁移的模型差异（只读） |

---

## 6. 30 秒速查 Q&A

### Q1：跑 `--autogenerate` 生成了空迁移（甚至全是 `drop_table`），最常见原因是什么？

十有八九是 `alembic/env.py` 里漏写了 `import app.models`（或新模型文件没被导入），导致 `Base.metadata` 是空的。

### Q2：为什么不能在 `alembic.ini` 里直接写死 `sqlalchemy.url`？

`alembic.ini` 要提交进 Git，写死会把数据库密码泄漏到仓库里；同时也没法在开发库与测试库之间动态切换。

### Q3：已经执行过或推送出去的迁移脚本，发现小问题能直接改旧文件吗？

绝对不能。只有**本地刚生成、既没落库也没推送**的草稿才能删掉重来；已经生效的迁移必须用新的一条 `alembic revision` 往前增量叠加。

### Q4：`--autogenerate` 最容易翻车的两个盲区是什么？

一是重命名列会被误判成 `drop_column + add_column`（直接丢旧列数据），二是修改 `CHECK` 约束表达式默认检测不到；所以生成草稿后必须逐行人工审阅。
