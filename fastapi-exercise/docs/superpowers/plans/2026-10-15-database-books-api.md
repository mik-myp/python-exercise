# PostgreSQL 书单后端练习计划：Pydantic + SQLAlchemy ORM 分层版

> **目标：** 将 `backend/memory-plus` 的内存书单迁移到 PostgreSQL，理解 Pydantic API 模型、SQLAlchemy ORM 模型、数据库行和 JSON 响应之间的类型转换。  
> **技术边界：** 只使用 FastAPI、Pydantic、SQLAlchemy 2.x ORM、PostgreSQL、psycopg 3 驱动、pwdlib/Argon2、PyJWT。  
> **明确不使用：** SQLModel、Alembic、数据库迁移、异步 SQLAlchemy、Repository/Service 抽象层、测试框架。

## 设计决策

### 1. Pydantic 与 SQLAlchemy 分开

本版最重要的学习点是两层模型不是同一个东西：

```text
HTTP JSON
  -> Pydantic Schema：API 输入 / 输出边界
  -> SQLAlchemy ORM Model：Python 对象与数据库行的映射
  -> PostgreSQL row：磁盘中的实际数据
```

对应文件：

```text
app/schemas.py  # Pydantic 模型
app/orm.py      # SQLAlchemy ORM 模型
```

命名也分开：

```text
UserCreate / UserPublic / BookCreate / BookUpdate / BookPublic  # Pydantic
UserORM / BookORM                                               # SQLAlchemy
```

不用 `UserStored` 和 `BookStored`，因为数据库版没有单独的内存存储模型；`UserORM` 和 `BookORM` 就是对数据库行的 Python 表示。

### 2. 第一版使用同步 SQLAlchemy

FastAPI 路由写成普通 `def`，让 FastAPI 放到线程池执行；SQLAlchemy 使用同步 `Session`。

理由：

- 同步 `Session` 的学习链路更直观：创建 engine -> 开 session -> query -> commit。
- 先理解 ORM 对象和事务，再引入 async engine、async session、await 的复杂度。
- 后续可以单独演进 async 版，不与 SQLModel 混在一起。

### 3. 数据库使用 PostgreSQL 原生 UUID

内存版为了减少概念，统一使用 `str(uuid4())`。数据库版改用更标准的表示：

```text
Python / Pydantic / SQLAlchemy: uuid.UUID
JWT sub:                         str(user.id)
PostgreSQL column:               UUID
HTTP JSON:                       字符串
```

也就是说：

```python
user.id                       # uuid.UUID
str(user.id)                  # JWT sub 需要的 str
UUID(token_subject)           # 查数据库前转回 uuid.UUID
BookPublic.id                 # uuid.UUID，JSON 序列化后是字符串
```

这正好练习“当前数据是什么类型、转换后是什么类型、最终存入什么类型”。

### 4. 第一版用 `create_all()` 建表，不做迁移

应用启动时调用：

```python
Base.metadata.create_all(engine)
```

这是学习版约定。等表结构稳定后，再单独引入 Alembic 学习迁移。不要在业务迭代中长期依赖 `create_all()` 修改已有表结构。

### 5. 环境变量直接用 `os.getenv`

为了保持依赖边界，不引入 pydantic-settings 和 python-dotenv。

必需环境变量：

```text
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/memory_plus
SECRET_KEY=development-only-secret
```

`SECRET_KEY` 从环境变量读取，避免使用教程里的公开密钥。

## 目录结构

新建：

```text
backend/database-plus/
  README.md
  pyproject.toml
  .python-version
  .env.example
  app/
    __init__.py
    database.py
    orm.py
    schemas.py
    security.py
    dependencies.py
    main.py
    routers/
      __init__.py
      users.py
      books.py
```

各文件职责：

| 文件 | 职责 |
| --- | --- |
| `database.py` | 创建 engine、SessionLocal、`get_db()` 依赖 |
| `orm.py` | 定义 users、books 数据库表和 ORM 模型 |
| `schemas.py` | 定义 API 输入、输出和 Token 模型 |
| `security.py` | 密码哈希、JWT 签发与解码 |
| `dependencies.py` | 从 Authorization header 解析当前 `UserORM` |
| `routers/users.py` | 注册、登录、当前用户 |
| `routers/books.py` | 书本 CRUD 和归属过滤 |
| `main.py` | 创建 FastAPI 应用、注册路由、启动时建表 |

## 数据表设计

### users

| 字段 | PostgreSQL 类型 | Python / ORM 类型 | 约束 |
| --- | --- | --- | --- |
| `id` | UUID | `uuid.UUID` | primary key，默认 `uuid4` |
| `username` | VARCHAR(50) | `str` | not null，全局唯一 |
| `hashed_password` | TEXT | `str` | not null |

### books

| 字段 | PostgreSQL 类型 | Python / ORM 类型 | 约束 |
| --- | --- | --- | --- |
| `id` | UUID | `uuid.UUID` | primary key，默认 `uuid4` |
| `owner_id` | UUID | `uuid.UUID` | foreign key -> users.id，on delete cascade |
| `title` | TEXT | `str` | not null |
| `author` | TEXT | `str` | not null |
| `status` | VARCHAR(16) | `str` | not null，check 限制三种状态 |

组合唯一约束：

```text
(owner_id, title, author)
```

数据库层面保证“同一个用户不能保存重复的书名 + 作者组合”。

`status` 第一版用 `VARCHAR(16) + CheckConstraint`，不使用 PostgreSQL 原生 enum，避免把数据库枚举迁移和 SQLAlchemy 入门绑在一起。

## API 模型

| Pydantic 模型 | 字段 | 用途 |
| --- | --- | --- |
| `UserCreate` | `username`、`password` | 注册输入 |
| `UserPublic` | `id: UUID`、`username` | 用户输出 |
| `Token` | `access_token`、`token_type` | 登录输出 |
| `BookCreate` | `title`、`author`、`status` 默认 `want` | 创建输入 |
| `BookUpdate` | 三个业务字段均可省略 | PATCH 输入 |
| `BookPublic` | `id: UUID` 和三个业务字段 | 书本输出 |

校验规则沿用内存版：

- 用户名去两端空白，1～50。
- 密码 8～128。
- 书名、作者去两端空白且非空。
- 状态只允许 `want`、`reading`、`finished`。
- 创建和更新模型 `extra="forbid"`，拒绝客户端提交 `id`、`owner_id`。
- PATCH 显式 `null` 返回 422，空对象返回原记录。

## 关键类型流

### 注册

```text
JSON
  -> UserCreate(username=str, password=str)
  -> get_password_hash(password) -> hashed_password=str
  -> uuid4() -> UUID
  -> UserORM(id=UUID, username=str, hashed_password=str)
  -> session.add(UserORM)
  -> session.commit()
  -> PostgreSQL users row
  -> UserPublic(id=UUID, username=str)
  -> JSON 中 id 是字符串
```

### 登录

```text
OAuth2 form(username=str, password=str)
  -> select UserORM where username = ...
  -> verify_password(password, hashed_password) -> bool
  -> create_access_token(str(user.id))
  -> Token(access_token=str)
```

### 当前用户

```text
Authorization: Bearer <token>
  -> decode token -> payload dict
  -> payload["sub"] -> str
  -> UUID(sub) -> uuid.UUID
  -> select UserORM where id = UUID
  -> UserORM
```

依赖返回 `UserORM`，不是 `UserPublic`。路由需要响应时再转换为 `UserPublic`。

### 创建书本

```text
JSON + 当前 UserORM
  -> BookCreate(title=str, author=str, status=str)
  -> BookORM(id=UUID, owner_id=user.id: UUID, ...)
  -> session.add / commit
  -> BookPublic.model_validate(book_orm)
  -> JSON id / owner 相关值按规则序列化
```

### 单本查询

```text
路径 /books/{book_id}
  -> FastAPI / Pydantic 将路径字符串解析为 UUID
  -> select BookORM
       where Book.id == book_id
       where Book.owner_id == current_user.id
  -> BookORM | None
  -> BookPublic
```

### PATCH

```text
BookUpdate
  -> model_dump(exclude_unset=True) -> dict
  -> 显式 null 检查
  -> setattr(book_orm, key, value)
  -> flush 后按最终 title/author 查重
  -> commit
  -> refresh(book_orm)
  -> BookPublic
```

先用 ORM 属性赋值，再提交事务；失败时回滚，不保留半成品。

## 分轮任务

### 第一轮：项目与数据库连接

- [ ] 新建 `backend/database-plus`。
- [ ] 添加依赖：FastAPI standard、SQLAlchemy、psycopg binary、pwdlib Argon2、PyJWT。
- [ ] 创建 `.env.example`，只写变量名和连接串格式，不写真实密码。
- [ ] 实现 `database.py`：
  - 从 `DATABASE_URL` 创建 `create_engine()`。
  - 创建 `sessionmaker(bind=engine, expire_on_commit=False)`。
  - 实现 `get_db()`，用 `with SessionLocal() as session: yield session`。
- [ ] 实现健康检查 `/health`，可以先返回应用状态，再逐步确认数据库可连接。

**学习重点：** engine 属于应用级对象，Session 属于一次请求级工作单元；`DATABASE_URL` 是连接配置，不是业务数据。

### 第二轮：ORM 表模型

- [ ] 在 `orm.py` 定义 `Base`、`UserORM`、`BookORM`。
- [ ] 用户表按设计建字段和唯一用户名约束。
- [ ] 书本表按设计建外键、组合唯一约束、状态 check 约束。
- [ ] 定义 `UserORM.books` 与 `BookORM.owner` 的 relationship。
- [ ] 在应用启动时调用 `Base.metadata.create_all(engine)`。

**学习重点：** `BookORM` 是 Python 对象，不代表已经插入数据库；`session.add()` 后还要 `commit()`。

### 第三轮：Pydantic schema 与安全工具

- [ ] 实现 `schemas.py` 中全部 API 模型。
- [ ] ID 字段统一声明为 `uuid.UUID`，不用 `str`。
- [ ] 为 public 模型开启 `from_attributes=True`，支持 `BookPublic.model_validate(book_orm)`。
- [ ] 迁移 `get_password_hash()`、`verify_password()`、JWT 签发和解码。
- [ ] `SECRET_KEY` 从环境变量读取。
- [ ] JWT `sub` 保存 `str(user.id)`。

**学习重点：** Pydantic 负责边界校验和序列化；SQLAlchemy 负责数据库映射。两者可以字段相似，但不能混成一个概念。

### 第四轮：注册、登录、当前用户

- [ ] `POST /register`：查用户名 -> 密码哈希 -> 建 `UserORM` -> commit。
- [ ] 用户名冲突返回 409。
- [ ] `POST /login`：OAuth2 表单 -> 查询用户 -> 校验密码 -> 返回 Token。
- [ ] `GET /user/me`：依赖返回当前 `UserORM`，响应转换成 `UserPublic`。
- [ ] 实现 `get_current_user`：
  - 提取 token。
  - 解码 payload。
  - `sub: str -> UUID`。
  - 查询 `UserORM`。
- [ ] 认证失败统一 401，并带 `WWW-Authenticate: Bearer`。

**学习重点：** JWT 里不能存 UUID 对象；`sub` 是字符串。查数据库前要转回 `UUID`。

### 第五轮：创建与单本查询

- [ ] `POST /books`：
  - 使用当前用户依赖。
  - `BookCreate -> BookORM`。
  - `owner_id=current_user.id`。
  - commit 后返回 `BookPublic`。
- [ ] 数据库唯一约束兜底，并发冲突时回滚并返回 409。
- [ ] `GET /books/{book_id}`：
  - 路径参数声明为 `UUID`。
  - 查询同时匹配书本 ID 和当前用户 ID。
  - 查不到返回 404。

**学习重点：** API 路径是字符串，Pydantic 会解析成 UUID；SQLAlchemy 最终用 UUID 值查询 PostgreSQL UUID 列。

### 第六轮：PATCH、DELETE、列表

- [ ] `PATCH /books/{book_id}`：
  - `BookUpdate -> dict[str, object]`。
  - 拒绝显式 null。
  - 空对象返回原记录。
  - 对 ORM 属性赋值。
  - 按最终 title + author 查重。
  - commit + refresh 后返回 public。
- [ ] `DELETE /books/{book_id}`：
  - 查询当前用户自己的书。
  - `session.delete()`。
  - commit。
  - 返回 204 空响应。
- [ ] `GET /books`：
  - `where owner_id == current_user.id`。
  - `order_by(Book.id.asc())`。
  - 返回 `list[BookPublic]`。

**学习重点：** ORM 对象属性修改只是待提交变化；`commit()` 才落库。DELETE 的响应体为空。

### 第七轮：整理事务与错误边界

- [ ] 确认注册、创建、更新、删除都显式 commit。
- [ ] 捕获 `IntegrityError`，回滚后转换业务错误：
  - 用户名唯一冲突 -> 409。
  - 同用户书名作者组合冲突 -> 409。
- [ ] 不把 SQL 错误原文返回给客户端。
- [ ] 确认 public schema 不包含 `hashed_password`、`owner_id`。
- [ ] 用 `/docs` 手动调用完整流程：注册 -> 登录 -> 创建 -> 列表 -> 单本 -> PATCH -> DELETE。

**学习重点：** 查询失败、校验失败、唯一约束失败分别发生在不同层；不要全部笼统写成 500。

## 手动验证流程

不创建测试框架，按下面顺序在 `/docs` 手动验证：

1. `GET /health` 返回 200。
2. 注册用户成功，返回 `id`。
3. 重复注册同一用户名，返回 409。
4. 登录成功，拿到 token。
5. `GET /user/me` 返回当前用户。
6. 创建书本成功，返回 201。
7. 同一用户重复创建同书名作者，返回 409。
8. 列表只包含当前用户书本。
9. 单本查询成功。
10. PATCH 空对象返回原记录。
11. PATCH 显式 null 返回 422。
12. PATCH 修改作者成功。
13. DELETE 成功返回 204。
14. 再次查同 ID 返回 404。

## 阅读顺序

1. `pyproject.toml`：确认没有 SQLModel、Alembic、异步依赖。
2. `app/database.py`：engine 与 Session 从哪里来。
3. `app/orm.py`：数据库行如何映射成 Python 对象。
4. `app/schemas.py`：HTTP 边界如何校验和序列化。
5. `app/security.py`：密码与 JWT 类型转换。
6. `app/dependencies.py`：token 如何变成当前 `UserORM`。
7. `app/routers/users.py`：用户接口。
8. `app/routers/books.py`：书本接口。
9. `app/main.py`：应用组装与建表。

## 与后续 SQLModel 版的对照

本版先建立两个概念：

```text
Pydantic Schema：接口边界
SQLAlchemy ORM：数据库映射
```

后续 SQLModel 版再观察它如何让一个类同时承担两种角色：

```text
SQLModel -> Pydantic 校验
SQLModel -> SQLAlchemy 表映射
```

只有先分开学清楚，才能判断“合体方案”降低了哪些重复，又隐藏了哪些边界。
