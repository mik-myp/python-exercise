# 04 · v2 数据库版接口与模型设计

状态：**已确认的目标设计**；实际实现进度见[学习背景](../../../学习背景.md)

最近更新：2026-11-23

配合[共同接口契约](../API.md)阅读。所有接口相对于 `/api/v2`。本设计以 v1 的业务经验为基础扩展，不要求数据库版复用或修改 v1 的内部代码。

## 1. 目标与业务范围

用户可以拥有个人书架、阅读状态、评分、阅读日期和个人标签。同一本共享书目可以出现在多个用户的书架中，但每个人的阅读记录、评分和标签各自独立。使用 PostgreSQL 与同步 SQLAlchemy 保存数据，服务重启后已提交的数据保留。

首版不包含书目编辑或管理后台、作者表、ISBN、封面上传、长文本笔记、标签合并、用户删除、数据迁移、账户共享、refresh token 或社交功能。此处的“首版”指数据库版 v2 的本次设计范围。

## 2. 实体关系与数据库模型

```mermaid
erDiagram
    USER ||--o{ BOOKSHELF_ENTRY : owns
    BOOK ||--o{ BOOKSHELF_ENTRY : describes
    USER ||--o{ TAG : owns
    BOOKSHELF_ENTRY ||--o{ ENTRY_TAG : has
    TAG ||--o{ ENTRY_TAG : classifies
```

用户与书架记录、用户与标签均为一对多；书架记录与标签通过关联表多对多。以下是数据库业务约束，不是可直接复制的 ORM 代码。字段的数据库长度和请求模型校验需一致；约束从首版设置稳定名称。

### `users`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | 字符串 UUID，主键 | 服务端生成 |
| `username` | 1～50 字符，非空，唯一 | 按共同契约去除两端空白后保存 |
| `password_hash` | 字符串，非空 | 密码哈希，只供内部认证 |

### `books`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | 字符串 UUID，主键 | 书目 ID |
| `title` | 1～200 字符，非空 | 清理后书名 |
| `author` | 1～100 字符，非空 | 清理后作者显示名 |

`UNIQUE (title, author)`；相同清理后书名和作者视为同一本共享书目。输入校验与数据库约束均需拒绝空字符串；数据库实际长度与唯一约束为最终保护。数据库插入必须使用服务端已清理的值。去除两端空白的全部 Unicode 规则由应用层负责；不要假设数据库默认的 `trim` 与 Python 清理规则完全相同。唯一性采用精确、区分大小写且不合并 Unicode 形式的确定性比较（PostgreSQL 可为唯一性列采用 `C` 排序规则）；不能依赖部署环境中的默认排序规则。首版不提供修改或直接删除共享书目的接口。

### `bookshelf_entries`

| 字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `id` | 字符串 UUID，主键 | 个人书架记录 ID |
| `user_id` | 外键 → `users.id`，非空 | 用户归属 |
| `book_id` | 外键 → `books.id`，非空 | 对应共享书目 |
| `status` | 非空，默认 `want`，CHECK 限定三个状态 | 个人阅读状态 |
| `rating` | 可空整数，CHECK 为 NULL 或 1～5 | 个人评分 |
| `started_at` | 可空日期 | 开始阅读日期 |
| `finished_at` | 可空日期 | 结束阅读日期 |
| `created_at` | 非空带时区时间，服务端生成 | 记录创建时间 |
| `updated_at` | 非空带时区时间，服务端维护 | 上次修改个人记录字段的时间 |

必须有 `UNIQUE (user_id, book_id)`；评分和状态约束由数据库与请求校验共同保护。日期独立填写：允许只填一个，两个都填写时 `started_at` 不得晚于 `finished_at`；该规则同时由请求后的完整候选数据校验及数据库 CHECK 保护。日期不自动随 `status` 填充或清除，评分不因状态改变而改变。

`updated_at` 初始等于 `created_at`；仅个人记录字段真正变化时更新。空 PATCH 或相同值 PATCH 不改变它。关联/解除/重命名/删除标签不改变它。

### `tags` 与 `entry_tags`

| 表和字段 | 数据类型与约束 | 说明 |
|---|---|---|
| `tags.id` | 字符串 UUID，主键 | 标签 ID |
| `tags.user_id` | 外键 → `users.id`，非空 | 标签归属 |
| `tags.name` | 1～50 字符，非空 | 清理后的标签名称 |
| `tags.created_at` | 非空带时区时间，服务端生成 | 创建时间 |
| `entry_tags.entry_id` | 外键 → `bookshelf_entries.id` | 记录 ID |
| `entry_tags.tag_id` | 外键 → `tags.id` | 标签 ID |

- `tags` 有 `UNIQUE (user_id, name)`；不同用户可以有同名标签。同一用户中按共同契约的精确比较规则判重，数据库唯一约束使用与书目相同的确定性比较；`users.username` 也采用该比较规则。
- `entry_tags` 以 `(entry_id, tag_id)` 作为复合主键，避免重复关联。
- 删除书架记录时删除其关联，不删除书目或标签；删除标签时删除其关联，不删除记录或书目。
- 给记录关联标签时，服务端必须分别确认记录和标签都属于当前用户；外键能证明目标存在，但单靠外键不能证明两者同属当前用户。

## 3. 请求和响应模型

### `EntryCreate`

| 字段 | 类型 | 规则 |
|---|---|---|
| `title` | string | 必填，清理后 1～200 字符 |
| `author` | string | 必填，清理后 1～100 字符 |
| `status` | string | 可省略；默认 `want`；三种状态之一，不接受 `null` |
| `rating` | integer 或 null | 可省略，默认 `null`；整数 1～5 |
| `started_at` | `YYYY-MM-DD` 或 null | 可省略，默认 `null` |
| `finished_at` | `YYYY-MM-DD` 或 null | 可省略，默认 `null` |

`rating` 必须是 JSON 整数，不接受字符串、布尔值或小数。日期必须是实际存在的 ISO 日期，两个非空时开始日期不晚于结束日期。创建时不接受标签；先创建记录和标签，再通过关联接口添加。未知字段拒绝。仅同时提供两个非空日期且先后顺序无效时，创建请求返回 422，并按共同契约的校验错误数组格式描述；不创建书目或记录。

### `EntryUpdate`

| 字段 | 可省略 | 显式 `null` | 规则 |
|---|---|---|---|
| `status` | 是 | 拒绝 | 三种状态之一 |
| `rating` | 是 | 清空评分 | JSON 整数 1～5 或 null |
| `started_at` | 是 | 清空日期 | 有效日期或 null |
| `finished_at` | 是 | 清空日期 | 有效日期或 null |

只允许这些字段。`title`、`author`、`book_id`、`user_id`、`tags` 均为未知字段，返回 422。`{}` 合法且不更改记录。用输入合并原有字段后，对完整候选结果校验日期顺序；无效时返回 422，记录保持原样。比如原结束日期是 `2026-11-15`，仅把开始日期改为 `2026-11-16` 也不合法；可在同一个 PATCH 同时调整结束日期或将其清空。

### `TagCreate` 与 `TagUpdate`

两个模型均只允许 `name` 一个字段；它均为必填的 string，清理后 1～50 字符，不接受 `null`。`TagUpdate` 使用 PATCH，但本次只有一个可修改字段，因此 `{}` 返回 422。重复名称返回 409，修改成自己原来的名称是成功的无变化操作。

### `TagPublic`

```json
{
  "tag_id":"33333333-3333-4333-8333-333333333333",
  "name":"Python",
  "created_at":"2026-11-16T08:30:00Z"
}
```

### `EntryPublic`

```json
{
  "entry_id":"22222222-2222-4222-8222-222222222222",
  "book":{
    "book_id":"44444444-4444-4444-8444-444444444444",
    "title":"Python 入门",
    "author":"示例作者"
  },
  "status":"reading",
  "rating":4,
  "started_at":"2026-11-01",
  "finished_at":null,
  "tags":[
    {"tag_id":"33333333-3333-4333-8333-333333333333","name":"Python","created_at":"2026-11-16T08:30:00Z"}
  ],
  "created_at":"2026-11-16T08:30:00Z",
  "updated_at":"2026-11-16T08:30:00Z"
}
```

完整响应总包含示例中的所有字段；未评分、未设置日期时使用 `null`，无标签时 `tags: []`。`tags` 按标签 `created_at` 升序，时间相同时按 `tag_id` 字符串升序。公开响应不包含 `user_id`、密码哈希或 ORM 内部字段。

## 4. 书架接口

公共的健康、注册、登录、当前用户接口见[共同契约](../API.md)。以下接口全部需要认证。

| 方法与路径 | 请求 | 成功 | 其他状态 |
|---|---|---|---|
| `POST /entries` | `EntryCreate` | 201，`EntryPublic` | 401、409、422 |
| `GET /entries` | 可选查询参数 | 200，分页对象 | 401、404、422 |
| `GET /entries/{entry_id}` | 无 | 200，`EntryPublic` | 401、404 |
| `PATCH /entries/{entry_id}` | `EntryUpdate` | 200，`EntryPublic` | 401、404、422 |
| `DELETE /entries/{entry_id}` | 无 | 204，空响应 | 401、404 |

### 创建：`POST /entries`

```json
{
  "title":"Python 入门",
  "author":"示例作者",
  "status":"reading",
  "rating":4,
  "started_at":"2026-11-01"
}
```

服务端根据清理后的 `title + author` 查找共享书目：存在则复用，不存在则创建；然后为当前用户创建记录。成功返回 201 和完整 `EntryPublic`，其中 `finished_at` 为 `null`、`tags` 为 `[]`。同一用户重复添加同一书目返回 409 `{"detail":"该书已在书架中"}`；其他用户可添加同一书目并各自保存个人状态和标签。

书目与书架记录写入属于同一业务事务；任何步骤失败均整体回滚。并发时由数据库 `UNIQUE` 保证书目唯一以及个人收藏唯一；仅先查再插不足以提供这一保证。数据库版学习中须处理两个用户同时创建同一新书目的唯一冲突：可使用 PostgreSQL 的 `INSERT ... ON CONFLICT DO NOTHING` 后再查询，或使用明确可恢复的事务方案；唯一冲突导致的 Session 回滚和异常转换需实际讲解。这里规定行为，不预写 ORM 答案。

### 列表：`GET /entries`

| 查询参数 | 规则 | 默认 |
|---|---|---|
| `offset` | 非负整数，从第 0 条开始跳过 | `0` |
| `limit` | 整数，1～100 | `20` |
| `q` | 可选字符串，去两端空白后 1～100 字符 | 不过滤 |
| `status` | 可选，`want`、`reading`、`finished` | 不过滤 |
| `tag_id` | 可选，当前用户拥有的标签 ID | 不过滤 |
| `sort` | `created_at_desc` 或 `created_at_asc` | `created_at_desc` |

所有过滤条件同时生效。`q` 为**区分大小写的字面子串**：匹配书名或作者，不将 `%`、`_` 或反斜杠解释为通配符或转义；不做分词、大小写或拼音转换。`q=` 或只有空白视为无效，返回 422；前端清空搜索时省略该参数。`tag_id` 不存在或不属于当前用户返回 404 `{"detail":"标签不存在"}`，不泄露其他用户标签。无效 `offset`、`limit`、状态、排序或未知查询参数返回 422。

排序先按 `created_at` 指定方向，时间相同时固定按 `entry_id` 字符串升序。`total` 是过滤后、分页前的条数；`items` 仅包含本页。`offset` 超出总数时 `items` 为空，`total` 仍为实际总数；增删记录时 offset 分页不保证跨请求快照一致。

```json
{
  "items":[
    {
      "entry_id":"22222222-2222-4222-8222-222222222222",
      "book":{"book_id":"44444444-4444-4444-8444-444444444444","title":"Python 入门","author":"示例作者"},
      "status":"reading",
      "rating":4,
      "started_at":"2026-11-01",
      "finished_at":null,
      "tags":[],
      "created_at":"2026-11-16T08:30:00Z",
      "updated_at":"2026-11-16T08:30:00Z"
    }
  ],
  "total":1,
  "offset":0,
  "limit":20
}
```

空书架：`{"items":[],"total":0,"offset":0,"limit":20}`。查询从数据库只读取当前用户的记录，不能先分页全站数据再按用户过滤。

### 详情、更新和删除

- 目标不存在或不属于当前用户：404 `{"detail":"书架记录不存在"}`。
- PATCH 成功返回完整 `EntryPublic`；如果输入或合并后日期顺序无效，返回 422，原记录和 `updated_at` 不变。只要是校验错误，其 `detail` 都采用共同契约的数组形状；跨字段日期冲突可把 `loc` 标为 `["body"]`。
- DELETE 删除个人记录及其标签关联，返回 204 空响应；不删除共享书目或标签。再次删除返回 404。

## 5. 标签接口

所有标签接口都需要认证，均操作当前用户自己的资源。

| 方法与路径 | 请求 | 成功 | 其他状态 |
|---|---|---|---|
| `POST /tags` | `{"name":"Python"}` | 201，`TagPublic` | 401、409、422 |
| `GET /tags` | 无查询参数 | 200，`TagPublic[]` | 401、422 |
| `PATCH /tags/{tag_id}` | `{"name":"后端"}` | 200，`TagPublic` | 401、404、409、422 |
| `DELETE /tags/{tag_id}` | 无 | 204，空响应 | 401、404 |
| `PUT /entries/{entry_id}/tags/{tag_id}` | **无请求体** | 204，空响应 | 401、404、409 |
| `DELETE /entries/{entry_id}/tags/{tag_id}` | 无请求体 | 204，空响应 | 401、404 |

- `GET /tags` 按 `created_at` 升序、相同时按 `tag_id` 字符串升序；没有标签返回 `[]`。
- 同一用户创建或重命名为已有的其他标签名返回 409 `{"detail":"标签名称已存在"}`；不同用户可用同名标签。重命名后，关联该标签的所有个人记录在下一次读取时显示新名称。
- 删除标签连同关联一起删除，记录保留；再次删除为 404 `{"detail":"标签不存在"}`。
- 关联时，记录不存在或不属于当前用户返回 404 `{"detail":"书架记录不存在"}`；标签不存在或不属于当前用户返回 404 `{"detail":"标签不存在"}`。重复关联返回 409 `{"detail":"标签已关联"}`。
- 解除关联时，记录、标签不存在或不归属均按上述 404；两者都存在但未关联时返回 404 `{"detail":"标签关联不存在"}`。成功为 204 空响应。
- 仅一项资源有问题时按上述文案区分；多个条件同时失败时客户端不能依赖哪项先判断。每次关联或解除作为一个事务完成。

## 6. 值得重点观察的场景

这些是待学习和验收的目标，不代表已经实现：

1. 两人加入相同书名和作者，共享一个 `book_id`，各自拥有不同 `entry_id`、状态、评分和标签。
2. 同一用户重复添加得到 409，数据库只保留一条个人记录；两个用户可并发创建相同新书目而不形成重复书目。
3. 用户 A 无法读取、修改、删除 B 的记录或标签，也无法把 B 的标签关联到 A 的记录。
4. PATCH 省略评分保留原值，显式 `null` 清空评分；非法状态、评分、日期和额外字段拒绝，失败不更改数据。
5. 两个日期的先后顺序通过完整候选数据校验；状态独立于日期和评分。
6. 标签重命名影响关联展示；删除标签只清关联；删除书架记录不删除书目和标签。
7. 查询的 `total`、分页、排序及联合过滤符合定义，`q` 中 `%`、`_` 只是字面字符。
8. 服务重启后已提交数据仍在；约束失败后事务回滚，不留下半成品；重新请求仍能正常使用数据库。

## 7. 学习与技术边界

本设计对应 [学习路线](../../../学习路线.md#stage-1--生产级后端底座memory-v2) Stage 1 的首期核心后端底座（随后在同一工程内通过 Alembic 增量扩展 `reading_notes` 与 Stage 2～4 的 LLM、RAG、Agent 能力）。

启动业务路由前先补齐生成器、`yield` 每请求 Session 生命周期，以及 `def`（线程池）与 `async def`（事件循环）的运行边界；Session 严禁跨请求共享。从 Stage 1 起使用 Docker Compose 管理 PostgreSQL（内置 `pgvector`）、使用 Alembic 管理迁移，并用 `pytest` 覆盖认证、归属隔离、约束与事务回滚。

资料：[SQLAlchemy：Session 与事务](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html)、[PostgreSQL：唯一约束](https://www.postgresql.org/docs/current/ddl-constraints.html#DDL-CONSTRAINTS-UNIQUE-CONSTRAINTS)、[Pydantic：序列化与 exclude_unset](https://docs.pydantic.dev/latest/concepts/serialization/#excluding-and-including-fields-based-on-their-value)。
