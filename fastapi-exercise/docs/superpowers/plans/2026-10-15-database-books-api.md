# PostgreSQL 书单后端企业级设计与实施计划：Pydantic + SQLAlchemy ORM 分层版

> **文档状态（2026-10-23）：未启用的参考草案。** 本稿规划新建 `backend/database-plus/`，与当前[学习路线](../../../../学习路线.md)中“把现有 `memory` 项目接入数据库且当前不新增业务项目”的安排不一致。除非学习者明确选择新的独立项目方案，否则不得按本稿开始创建目录或实施任务；继续 ORM 前应先修订或归档本计划。

> **目标：** 以企业级 API 规范设计并实现 PostgreSQL 版个人书单后端，重点理解 HTTP 契约、Pydantic Schema、SQLAlchemy ORM、数据库约束、事务边界和错误语义。  
> **核心边界：** Pydantic 负责 API 边界，SQLAlchemy ORM 负责数据库映射，不使用 SQLModel 合体方案。  
> **学习策略：** 先完成可运行、可观察、契约清晰的核心版；迁移、部署、限流等生产增强项按后续阶段引入，不与 ORM 入门混在一起。

## 1. 范围与技术决策

### 1.1 本阶段实现

- 注册、登录、获取当前用户。
- 书本创建、分页列表、筛选、单本查询、部分更新、删除。
- PostgreSQL 原生 UUID 主键。
- Pydantic v2 请求 / 响应模型。
- SQLAlchemy 2.x typed ORM。
- OAuth2 Password + Bearer JWT 认证。
- 统一错误响应结构。
- OpenAPI 接口文档元数据与示例。
- 健康检查：liveness 与 readiness。
- 数据库唯一约束、外键、索引、事务边界。

### 1.2 本阶段不实现

- SQLModel。
-刷新令牌、退出登录、邮箱注册、找回密码。
- 多租户、管理员权限、软删除。
- 异步 SQLAlchemy。
- Redis 缓存、消息队列、分布式锁。
- 生产部署与容器编排。
- 自动化测试框架；本阶段仍以 `/docs` 手动验收为主。企业生产化时测试需要另立计划，不混入当前学习目标。

### 1.3 关键决策

| 决策 | 选择 | 原因 |
| --- | --- | --- |
| ORM | SQLAlchemy 2.x typed ORM | 与 Pydantic 分层清楚，先理解 API 模型和数据库映射的差异 |
| 驱动 | psycopg 3 同步驱动 | 学习链路直观；FastAPI 同步路由在线程池执行 |
| 主键 | PostgreSQL UUID | 分布式生成友好，避免自增 ID 暴露业务规模 |
| API 版本 | `/api/v1` | 从数据库版开始建立版本化路径，避免以后破坏客户端 |
| 分页 | 页码 + 页大小 | 简单直观，适合当前规模；游标分页后续单独学习 |
| 排序 | `created_at DESC, id DESC` | 按创建时间倒序，`id` 作为稳定兜底排序 |
| 删除 | 物理删除 | 当前资源是个人书单，无审计要求 |
| 不存在与他人资源 | 统一 404 | 避免泄露资源是否存在 |
| 迁移 | 先 `create_all()`，后续 Alembic | 第一轮降低概念数量；企业生产目标必须引入迁移 |

## 2. 企业级目录结构

目标结构：

```text
backend/database-plus/
  README.md
  pyproject.toml
  .python-version
  .env.example
  app/
    __init__.py
    main.py
    core/
      __init__.py
      config.py
      security.py
      errors.py
    db/
      __init__.py
      engine.py
      session.py
      orm.py
    schemas/
      __init__.py
      common.py
      auth.py
      users.py
      books.py
    api/
      __init__.py
      v1/
        __init__.py
        router.py
        routes/
          __init__.py
          auth.py
          users.py
          books.py
          health.py
    services/
      __init__.py
      auth.py
      users.py
      books.py
    repositories/
      __init__.py
      users.py
      books.py
```

职责分层：

```text
Route / Schema
  只处理 HTTP 参数、状态码、认证入口、响应模型

Service
  处理业务规则：用户名冲突、密码校验、归属、重复书单、事务提交

Repository
  只封装 SQLAlchemy 查询和写入，不处理 HTTP

ORM
  只描述数据库表和关系

Config / Security / Errors
  分别处理配置、密码与 JWT、统一错误语义
```

路由中不直接写复杂 SQL；路由也不直接拼错误响应。

## 3. 环境与配置

### 3.1 必需环境变量

```text
APP_NAME=database-plus
ENV=local
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/memory_plus
SECRET_KEY=change-me
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:5173
```

生产环境要求：

- `SECRET_KEY` 必须来自安全管理的秘密，不使用示例值。
- `DATABASE_URL` 不提交到 Git。
- 不同环境使用不同数据库和密钥。
- 日志不输出密码、密码哈希、JWT、完整数据库连接串。

### 3.2 配置实现

第一版使用 `os.getenv` 和一个小型配置对象，不引入额外配置库。

配置读取规则：

| 变量 | 必填 | 默认值 | 校验 |
| --- | --- | --- | --- |
| `DATABASE_URL` | 是 | 无 | 必须以 `postgresql+psycopg://` 开头 |
| `SECRET_KEY` | 是 | 无 | 本地可用显式开发值；生产不可用默认值 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 否 | `30` | 正整数 |
| `ENV` | 否 | `local` | `local` / `production` |
| `CORS_ORIGINS` | 否 | 空 | 逗号分隔 URL |

应用启动时读取配置；配置不合法应快速失败，而不是等第一次请求才报错。

## 4. 数据库设计

### 4.1 users 表

| 字段 | PostgreSQL 类型 | Python / ORM 类型 | 约束 |
| --- | --- | --- | --- |
| `id` | UUID | `uuid.UUID` | primary key，应用生成 `uuid4` |
| `username` | VARCHAR(50) | `str` | not null，全局唯一 |
| `hashed_password` | TEXT | `str` | not null |
| `created_at` | TIMESTAMPTZ | `datetime` | not null，默认当前 UTC 时间 |
| `updated_at` | TIMESTAMPTZ | `datetime` | not null，更新时自动维护 |

### 4.2 books 表

| 字段 | PostgreSQL 类型 | Python / ORM 类型 | 约束 |
| --- | --- | --- | --- |
| `id` | UUID | `uuid.UUID` | primary key，应用生成 `uuid4` |
| `owner_id` | UUID | `uuid.UUID` | not null，foreign key -> `users.id`，`ON DELETE CASCADE` |
| `title` | VARCHAR(200) | `str` | not null，非空 |
| `author` | VARCHAR(100) | `str` | not null，非空 |
| `status` | VARCHAR(16) | `str` | not null，check 限制三种状态 |
| `created_at` | TIMESTAMPTZ | `datetime` | not null，默认当前 UTC 时间 |
| `updated_at` | TIMESTAMPTZ | `datetime` | not null，更新时自动维护 |

### 4.3 约束与索引

必须创建：

```sql
UNIQUE (username)

UNIQUE (owner_id, title, author)

CHECK (length(btrim(status)) > 0)
CHECK (status IN ('want', 'reading', 'finished'))

FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
```

查询索引：

```sql
INDEX ix_books_owner_created_at
  ON books (owner_id, created_at DESC, id DESC)

INDEX ix_books_owner_status_created_at
  ON books (owner_id, status, created_at DESC, id DESC)
```

数据库约束是最终防线。应用层可以提前查询并返回友好错误，但并发冲突必须依赖唯一约束并处理 `IntegrityError`。

## 5. 关键类型流

### 5.1 注册

```text
HTTP JSON
  -> UserCreate(username=str, password=str)
  -> get_password_hash(password) -> hashed_password=str
  -> uuid4() -> UUID
  -> UserORM(id=UUID, ...)
  -> session.add / commit / refresh
  -> PostgreSQL users row
  -> UserPublic(id=UUID, username=str, created_at=datetime)
  -> JSON：UUID 与 datetime 均序列化为字符串
```

### 5.2 登录

```text
OAuth2 form(username=str, password=str)
  -> UserRepository.get_by_username(username) -> UserORM | None
  -> verify_password(...) -> bool
  -> create_access_token(str(user.id)) -> JWT str
  -> Token(access_token=str, token_type="bearer", expires_in=int)
```

### 5.3 认证依赖

```text
Authorization: Bearer <token>
  -> oauth2_scheme 提取 token str
  -> decode_access_token(token) -> payload dict
  -> payload["sub"] -> str
  -> UUID(sub) -> UUID
  -> UserRepository.get_by_id(UUID) -> UserORM
  -> current_user: UserORM
```

认证依赖返回领域对象 `UserORM`，接口输出前再转换成 `UserPublic`。

### 5.4 创建书本

```text
BookCreate + current_user.id: UUID
  -> BookORM(owner_id=UUID, ...)
  -> session.add / flush
  -> commit
  -> BookPublic
```

### 5.5 查询书本

```text
book_id path string
  -> Pydantic / FastAPI 解析为 UUID
  -> WHERE books.id = :book_id AND books.owner_id = :owner_id
  -> BookORM | None
  -> BookPublic
```

### 5.6 PATCH

```text
BookUpdate
  -> model_dump(exclude_unset=True) -> dict[str, object]
  -> 显式 null 拒绝
  -> setattr(book_orm, key, value)
  -> flush
  -> 按最终 title + author 查重
  -> commit / refresh
  -> BookPublic
```

## 6. 通用 API 规范

### 6.1 基础路径

```text
/api/v1
```

完整示例：

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/users/me
GET  /api/v1/books
```

### 6.2 Content-Type

| 接口类型 | Content-Type |
| --- | --- |
| 注册、书本 JSON 接口 | `application/json` |
| 登录 OAuth2 表单 | `application/x-www-form-urlencoded` |
| 响应 | `application/json; charset=utf-8` |
| DELETE 成功 | 无响应体 |

### 6.3 时间与 ID

- ID 使用 UUID v4。
- JSON 中 UUID 是字符串。
- 时间使用 UTC。
- JSON 时间格式为 ISO 8601，例如：`2026-10-15T08:30:00Z`。
- 数据库时间列使用 `TIMESTAMPTZ`。

### 6.4 空值规则

- PATCH 中省略字段表示不修改。
- PATCH 中显式 `null` 返回 422。
- 响应中的业务字段不允许 `null`。
- 204 响应没有 body。

### 6.5 认证规则

除以下接口外，全部需要认证：

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /health/live
GET  /health/ready
```

请求头：

```http
Authorization: Bearer <access_token>
```

认证失败响应统一带：

```http
WWW-Authenticate: Bearer
```

## 7. 统一错误响应

### 7.1 响应结构

所有业务错误都使用统一结构：

```json
{
  "code": "BOOK_NOT_FOUND",
  "message": "图书不存在",
  "details": [],
  "request_id": "b7f0c6b1-2e77-4fbd-a4c0-1f68f4f23a92"
}
```

字段说明：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `code` | `str` | 机器可读错误码，稳定给前端使用 |
| `message` | `str` | 人类可读中文错误信息 |
| `details` | `list[ErrorDetail]` | 字段级错误；无则为空数组 |
| `request_id` | `str \| null` | 日志追踪 ID；存在则返回 |

`ErrorDetail`：

```json
{
  "field": "title",
  "message": "String should have at least 1 character"
}
```

### 7.2 错误码表

| HTTP | code | message | 场景 |
| --- | --- | --- | --- |
| 401 | `INVALID_CREDENTIALS` | 用户名或密码错误 | 登录失败 |
| 401 | `UNAUTHENTICATED` | 登录凭证无效或已过期 | 缺少、无效或过期 token |
| 404 | `BOOK_NOT_FOUND` | 图书不存在 | 书本不存在或不属于当前用户 |
| 409 | `USERNAME_EXISTS` | 用户名已存在 | 注册用户名冲突 |
| 409 | `BOOK_EXISTS` | 这本书已在书单中 | 同用户书名作者组合重复 |
| 422 | `VALIDATION_ERROR` | 请求参数不正确 | 请求体、路径、查询参数校验失败 |
| 500 | `INTERNAL_ERROR` | 服务器内部错误 | 未预期异常 |
| 503 | `DATABASE_UNAVAILABLE` | 数据库暂不可用 | readiness 检查失败 |

数据库唯一键冲突、连接失败不能把 SQL 原文、堆栈或连接串返回给客户端。

### 7.3 FastAPI 实现要求

- 自定义 `HTTPException` 处理器，把 `detail` 转为统一结构。
- 自定义 `RequestValidationError` 处理器，把 Pydantic 错误映射到 `VALIDATION_ERROR`。
- 自定义未捕获异常处理器，对外只返回 `INTERNAL_ERROR`，服务端日志记录完整异常。
- 请求 ID 可以先取 `X-Request-ID`，没有则生成 UUID；生产可由网关注入。
- 响应头回写 `X-Request-ID`。

## 8. 接口契约

## 8.1 `POST /api/v1/auth/register`

注册用户。

### 请求

```http
POST /api/v1/auth/register
Content-Type: application/json
```

```json
{
  "username": "mike",
  "password": "12345678"
}
```

### 请求参数

| 字段 | 类型 | 必填 | 约束 | 说明 |
| --- | --- | --- | --- | --- |
| `username` | string | 是 | 去两端空白后 1～50 | 用户名 |
| `password` | string | 是 | 8～128，不去空白 | 明文密码，仅请求传输中出现 |

额外字段拒绝。

### 成功响应

```http
201 Created
```

```json
{
  "id": "0d6b58ff-9a3f-4d33-91a0-e9686161d64e",
  "username": "mike",
  "created_at": "2026-10-15T08:30:00Z"
}
```

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 409 | `USERNAME_EXISTS` | 用户名已存在 |
| 422 | `VALIDATION_ERROR` | 参数不合法或包含额外字段 |

## 8.2 `POST /api/v1/auth/login`

登录并获取访问令牌。

### 请求

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded
```

```text
username=mike&password=12345678
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `username` | string | 是 | OAuth2 表单字段 |
| `password` | string | 是 | OAuth2 表单字段 |

### 成功响应

```http
200 OK
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `INVALID_CREDENTIALS` | 用户名或密码错误 |
| 422 | `VALIDATION_ERROR` | 表单字段缺失 |

登录时用户不存在也执行一次 dummy Argon2 校验，降低通过响应时间猜测用户名是否存在的信号。

## 8.3 `GET /api/v1/users/me`

获取当前登录用户。

### 请求

```http
GET /api/v1/users/me
Authorization: Bearer <token>
```

### 成功响应

```http
200 OK
```

```json
{
  "id": "0d6b58ff-9a3f-4d33-91a0-e9686161d64e",
  "username": "mike",
  "created_at": "2026-10-15T08:30:00Z"
}
```

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | token 缺失、无效或过期 |

## 8.4 `POST /api/v1/books`

创建书本。

### 请求

```http
POST /api/v1/books
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "title": "FastAPI",
  "author": "Sebastián Ramírez",
  "status": "want"
}
```

### 请求参数

| 字段 | 类型 | 必填 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `title` | string | 是 | 去两端空白后 1～200 | 无 |
| `author` | string | 是 | 去两端空白后 1～100 | 无 |
| `status` | string | 否 | `want` / `reading` / `finished` | `want` |

额外字段拒绝，尤其是 `id`、`owner_id`、`created_at`、`updated_at`。

### 成功响应

```http
201 Created
```

```json
{
  "id": "a3a3b1d6-91d2-43e0-b8ed-c9eb9c61a2b3",
  "title": "FastAPI",
  "author": "Sebastián Ramírez",
  "status": "want",
  "created_at": "2026-10-15T08:35:10Z",
  "updated_at": "2026-10-15T08:35:10Z"
}
```

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | 未认证 |
| 409 | `BOOK_EXISTS` | 同用户重复书名作者 |
| 422 | `VALIDATION_ERROR` | 参数不合法或包含额外字段 |

## 8.5 `GET /api/v1/books`

分页获取当前用户书单。

### 查询参数

| 字段 | 类型 | 必填 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `page` | integer | 否 | >= 1 | `1` | 页码 |
| `page_size` | integer | 否 | 1～100 | `20` | 每页数量 |
| `status` | string | 否 | 枚举 | 无 | 按状态筛选 |
| `keyword` | string | 否 | 去空白后 0～100 | 无 | 精确场景之外的关键词筛选 |

`keyword` 匹配规则：

- 转为 PostgreSQL `ILIKE` 查询。
- 同时匹配 `title` 或 `author`。
- 服务端转义 `%`、`_`、`\`，避免用户输入改变通配语义。
- 空字符串视为未筛选。

排序固定为：

```text
created_at DESC, id DESC
```

### 成功响应

```http
200 OK
```

```json
{
  "items": [
    {
      "id": "a3a3b1d6-91d2-43e0-b8ed-c9eb9c61a2b3",
      "title": "FastAPI",
      "author": "Sebastián Ramírez",
      "status": "want",
      "created_at": "2026-10-15T08:35:10Z",
      "updated_at": "2026-10-15T08:35:10Z"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1,
  "has_next": false
}
```

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | 未认证 |
| 422 | `VALIDATION_ERROR` | 查询参数不合法 |

## 8.6 `GET /api/v1/books/{book_id}`

获取单本书。

### 路径参数

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `book_id` | UUID string | 是 | 要查询的书本 ID |

### 成功响应

```http
200 OK
```

响应体同单本 `BookPublic`。

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | 未认证 |
| 404 | `BOOK_NOT_FOUND` | 不存在或不属于当前用户 |
| 422 | `VALIDATION_ERROR` | `book_id` 不是合法 UUID |

## 8.7 `PATCH /api/v1/books/{book_id}`

部分更新书本。

### 请求

```http
PATCH /api/v1/books/a3a3b1d6-91d2-43e0-b8ed-c9eb9c61a2b3
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "status": "reading"
}
```

### 请求参数

| 字段 | 类型 | 必填 | 约束 | 说明 |
| --- | --- | --- | --- | --- |
| `title` | string | 否 | 去两端空白后 1～200 | 省略则不修改 |
| `author` | string | 否 | 去两端空白后 1～100 | 省略则不修改 |
| `status` | string | 否 | 三种状态枚举 | 省略则不修改 |

规则：

- 空对象 `{}` 返回原记录。
- 显式 `null` 返回 422。
- 额外字段拒绝。
- 查重基于更新后的完整 `title + author`。
- 全部校验通过后才提交事务。

### 成功响应

```http
200 OK
```

响应体为更新后的 `BookPublic`。

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | 未认证 |
| 404 | `BOOK_NOT_FOUND` | 不存在或不属于当前用户 |
| 409 | `BOOK_EXISTS` | 更新后与其他书重复 |
| 422 | `VALIDATION_ERROR` | 参数不合法或显式 null |

## 8.8 `DELETE /api/v1/books/{book_id}`

删除当前用户自己的书本。

### 请求

```http
DELETE /api/v1/books/a3a3b1d6-91d2-43e0-b8ed-c9eb9c61a2b3
Authorization: Bearer <token>
```

### 成功响应

```http
204 No Content
```

无响应体。

### 错误响应

| HTTP | code | 场景 |
| --- | --- | --- |
| 401 | `UNAUTHENTICATED` | 未认证 |
| 404 | `BOOK_NOT_FOUND` | 不存在或不属于当前用户 |
| 422 | `VALIDATION_ERROR` | `book_id` 不是合法 UUID |

## 8.9 `GET /health/live`

进程存活检查。

不访问数据库。

```http
200 OK
```

```json
{
  "status": "ok"
}
```

## 8.10 `GET /health/ready`

依赖可用性检查。

执行 SQLAlchemy：

```sql
SELECT 1
```

成功：

```http
200 OK
```

```json
{
  "status": "ok",
  "checks": {
    "database": "ok"
  }
}
```

失败：

```http
503 Service Unavailable
```

```json
{
  "status": "unavailable",
  "checks": {
    "database": "error"
  }
}
```

## 9. OpenAPI 文档规范

FastAPI 必须提供：

- OpenAPI 路径 `/api/v1/openapi.json`。
- Swagger UI 路径 `/api/v1/docs`。
- ReDoc 路径 `/api/v1/redoc`。
- API title、version、description。
- 每个接口 `summary` 和 `description`。
- Tags：`Health`、`Auth`、`Users`、`Books`。
- 所有请求和响应模型。
- 所有错误响应模型。
- UUID、枚举、分页、时间格式示例。
- OAuth2 Password Flow，`tokenUrl` 必须指向 `/api/v1/auth/login`。

接口命名示例：

```python
@router.post(
    "",
    response_model=BookPublic,
    status_code=status.HTTP_201_CREATED,
    summary="创建书本",
    description="为当前登录用户创建一本书。同一用户不能重复保存相同书名和作者组合。",
    responses={
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "书本已存在"},
    },
)
```

OpenAPI 是契约，不只是自动生成的附属品。接口变更时必须同步 schema、错误响应和文档示例。

## 10. 事务与并发规范

### 10.1 Session 生命周期

```python
def get_db():
    with SessionLocal() as session:
        yield session
```

一次请求一个 Session。

### 10.2 提交规则

- 查询接口不 commit。
- 注册、创建、更新、删除由 Service 显式 commit。
- flush 可用于生成约束错误或获得默认值，但不能替代 commit。
- Service 捕获业务可恢复错误后 rollback。
- 路由不直接管理事务细节。

### 10.3 并发冲突处理

注册用户名冲突：

```text
select username
  -> 未发现
  -> insert
  -> IntegrityError(unique username)
  -> rollback
  -> 409 USERNAME_EXISTS
```

创建或更新重复书本：

```text
应用层先检查
  -> 插入 / 更新
  -> 若并发产生 IntegrityError
  -> rollback
  -> 409 BOOK_EXISTS
```

不能只依赖“先查询是否重复”，因为两个请求可能同时通过检查。

## 11. 日志与可观察性

第一版使用 Python标准 `logging`。

必须记录：

- 请求方法、路径、状态码、耗时。
- request id。
- 用户 ID，认证成功后记录。
- 数据库连接失败、唯一键冲突、未捕获异常。

禁止记录：

- 明文密码。
- 密码哈希。
- access token。
- 完整数据库连接串。
- SQL 参数中的敏感值。

生产环境可后续接入结构化日志和 APM，但不改变当前业务代码边界。

## 12. 分轮实施计划

### 第一轮：项目骨架与配置

- [ ] 新建 `backend/database-plus`。
- [ ] 建立企业级目录结构。
- [ ] 配置环境变量读取与启动校验。
- [ ] 创建 SQLAlchemy engine 和 SessionLocal。
- [ ] 实现 `GET /health/live`。
- [ ] 挂载 `/api/v1` 空路由。

### 第二轮：数据库 ORM 模型

- [ ] 定义 `UserORM`、`BookORM`。
- [ ] 添加 UUID、外键、唯一约束、check 约束、索引、时间字段。
- [ ] 应用启动时 `create_all()`，仅作为第一阶段开发策略。
- [ ] 实现 `GET /health/ready`，执行 `SELECT 1`。

### 第三轮：统一契约与错误处理

- [ ] 定义通用 `ErrorResponse`、`ErrorDetail`。
- [ ] 自定义 `HTTPException` 处理器。
- [ ] 自定义请求校验错误处理器。
- [ ] 自定义未捕获异常处理器。
- [ ] 加入 request id 读取、生成与响应头。
- [ ] 定义所有用户和书本 Pydantic schema。

### 第四轮：注册、登录、当前用户

- [ ] 实现 UserRepository。
- [ ] 实现 Auth / User Service。
- [ ] 实现 `POST /api/v1/auth/register`。
- [ ] 实现 `POST /api/v1/auth/login`。
- [ ] 实现 `GET /api/v1/users/me`。
- [ ] 实现密码哈希、JWT 签发与解码。
- [ ] 用户名冲突和凭证错误使用统一错误结构。

### 第五轮：创建与单本查询

- [ ] 实现 BookRepository。
- [ ] 实现 `POST /api/v1/books`。
- [ ] 实现 `GET /api/v1/books/{book_id}`。
- [ ] 认证和归属规则统一在依赖与 repository 查询中处理。
- [ ] 捕获唯一键冲突并返回 409。

### 第六轮：分页列表与筛选

- [ ] 实现 `GET /api/v1/books`。
- [ ] 支持 `page`、`page_size`、`status`、`keyword`。
- [ ] ILIKE 通配符转义。
- [ ] 返回分页 metadata。
- [ ] 使用覆盖索引对应的稳定排序。

### 第七轮：PATCH 与 DELETE

- [ ] 实现 `PATCH /api/v1/books/{book_id}`。
- [ ] 区分省略字段与显式 null。
- [ ] 查重使用更新后的完整组合。
- [ ] 事务成功才提交，失败回滚。
- [ ] 实现 `DELETE /api/v1/books/{book_id}`。
- [ ] 成功返回 204 空响应。

### 第八轮：接口文档与手动验收

- [ ] 完善 OpenAPI metadata、tags、summary、description。
- [ ] 为所有接口补充成功与错误响应模型。
- [ ] 在 `/api/v1/docs` 完整手动验收。
- [ ] 检查 public schema 不泄露 `hashed_password`、`owner_id`。
- [ ] 检查错误响应结构一致。
- [ ] 检查数据库中用户数据隔离。

### 第九轮：企业化后续增强

以下项不阻塞当前学习版，但生产化前应规划：

- [ ] Alembic 迁移，替代 `create_all()`。
- [ ] 自动化测试与 CI。
- [ ] 请求日志中间件与结构化日志。
- [ ] 限流与暴力破解防护。
- [ ] 刷新令牌与登出策略。
- [ ] 连接池参数与超时配置。
- [ ] 部署配置、迁移执行顺序和健康检查编排。

## 13. 手动验收清单

1. `GET /health/live` 返回 200。
2. `GET /health/ready` 在 PostgreSQL 可用时返回 200。
3. 注册成功返回 201，响应不含密码或哈希。
4. 重复用户名返回 409 `USERNAME_EXISTS`。
5. 密码过短返回 422 `VALIDATION_ERROR`。
6. 登录成功返回 200 和 token。
7. 错误密码返回 401 `INVALID_CREDENTIALS`。
8. 无 token 获取 `/users/me` 返回 401 `UNAUTHENTICATED`。
9. 有效 token 获取当前用户返回 200。
10. 创建书本返回 201。
11. 创建重复书名作者返回 409 `BOOK_EXISTS`。
12. 列表默认按 `created_at DESC, id DESC` 排序。
13. `page_size=0` 返回 422。
14. `page_size=101` 返回 422。
15. `status=done` 返回 422。
16. `keyword=Fast` 能匹配书名或作者。
17. `keyword=%` 只按普通百分号字符处理，不变成全量通配。
18. 单本查询自己的书返回 200。
19. 查询不存在 UUID 返回 404。
20. 查询不合法 UUID 返回 422。
21. PATCH 空对象返回 200 和原记录。
22. PATCH `{"title": null}` 返回 422。
23. PATCH 修改状态成功，`updated_at` 改变。
24. PATCH 后与其他书重复返回 409。
25. DELETE 成功返回 204 且无 body。
26. 再次读取已删除书返回 404。
27. 所有错误响应都有 `code`、`message`、`details`。
28. 响应头包含 `X-Request-ID`。
29. OpenAPI 文档能完成授权并调用全部接口。
30. 数据库表中书本查询始终带 `owner_id` 条件。

## 14. 与 SQLModel 后续对照

本版先建立两个概念：

```text
Pydantic Schema：API 契约
SQLAlchemy ORM：数据库映射
```

后续 SQLModel 版再观察：

```text
SQLModel table=True  -> SQLAlchemy 表映射
SQLModel 校验能力    -> Pydantic 边界校验
```

只有先理解企业级 API 契约和 ORM 分层，才能评估 SQLModel 合体方案减少了哪些重复，又可能隐藏哪些边界。
