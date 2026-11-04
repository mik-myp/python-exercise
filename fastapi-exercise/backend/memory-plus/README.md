# Memory Plus：FastAPI 内存个人书单参考实现

这个项目是 `backend/memory` 练习的 AI 参考实现，包含注册、登录、当前用户、创建、单本查询、部分更新、删除和列表功能。它不是学习者完成度证明，也不要求学习者代码逐行与其一致；`memory` 的身份口径差异见根目录 TODO。数据只保存在当前 Python 进程内存里，重启应用后清空。

## 启动

```bash
cd backend/memory-plus
uv sync
uv run uvicorn app.main:app --reload
```

打开：

- API 文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

## 接口一览

| 方法 | 路径 | 认证 | 请求类型 | 成功响应 | 主要错误 |
| --- | --- | --- | --- | --- | --- |
| POST | `/register` | 否 | JSON `UserCreate` | `201 UserPublic` | `409` 用户名已存在 |
| POST | `/login` | 否 | OAuth2 表单 | `200 Token` | `401` 用户名或密码错误 |
| GET | `/user/me` | Bearer Token | 无 | `200 UserPublic` | `401` 凭证无效或已过期 |
| GET | `/books` | Bearer Token | 无 | `200 list[BookPublic]` | `401` |
| POST | `/books` | Bearer Token | JSON `BookCreate` | `201 BookPublic` | `409` 重复；`422` 校验失败 |
| GET | `/books/{book_id}` | Bearer Token | 路径参数 `str` | `200 BookPublic` | `404` 图书不存在 |
| PATCH | `/books/{book_id}` | Bearer Token | JSON `BookUpdate` | `200 BookPublic` | `404`；`409`；`422` |
| DELETE | `/books/{book_id}` | Bearer Token | 路径参数 `str` | `204` 空响应 | `404` 图书不存在 |

## 最重要的一条阅读线：当前类型、转换后类型、最终存储类型

### 注册

```text
HTTP JSON
  -> FastAPI/Pydantic: UserCreate
       username: str（已去两端空白，1～50）
       password: str（明文，8～128）
  -> get_password_hash(password): str（Argon2 哈希）
  -> uuid4(): UUID
  -> str(uuid4()): str（用户 ID）
  -> UserStored(id=str, username=str, hashed_password=str)
  -> memory_store.users[用户 ID str] = UserStored
  -> UserPublic(id=str, username=str)
```

`UserCreate`、`UserStored`、`UserPublic` 不是同一个模型的三个名字。它们分别约束客户端输入、内部完整记录和公开输出。

### 登录

```text
OAuth2 表单
  -> OAuth2PasswordRequestForm(username=str, password=str)
  -> 按用户名找到 UserStored
  -> verify_password(明文 str, 哈希 str) -> bool
  -> create_access_token(用户 ID str) -> JWT token str
  -> Token(access_token=str, token_type="bearer")
```

JWT 的 `sub` 是用户 ID 字符串。认证时类型流相反：

```text
Authorization: Bearer <token>
  -> oauth2_scheme 提取 token str
  -> decode_access_token(token) -> payload dict
  -> payload["sub"] -> 用户 ID str
  -> memory_store.users[用户 ID str] -> UserStored
  -> UserPublic
```

### 创建书本

```text
HTTP JSON
  -> BookCreate(title=str, author=str, status="want"|"reading"|"finished")
  -> uuid4(): UUID
  -> str(uuid4()): str（书本 ID）
  -> BookStored(id=str, title=str, author=str, status=str, owner_id=当前用户 ID str)
  -> memory_store.books[当前用户 ID str][书本 ID str] = BookStored
  -> BookPublic(id=str, title=str, author=str, status=str)
```

书本 ID 由服务端生成，`owner_id` 由认证依赖得到。二者都不信客户端请求体。

### PATCH 部分更新

```text
HTTP JSON
  -> BookUpdate(title?、author?、status?)
  -> model_dump(exclude_unset=True) -> dict[str, str | None]
  -> 显式 null 检查
  -> stored_book.model_dump() -> dict[str, str]（完整旧记录）
  -> candidate_data.update(update_data) -> dict[str, str]（完整候选记录）
  -> BookStored.model_validate(candidate_data) -> 新 BookStored
  -> 查重通过后写回 memory_store.books
  -> BookPublic
```

`exclude_unset=True` 用来区分“客户端没有提交字段”和“客户端显式提交了 null”。空对象 `{}` 返回原记录；`{"title": null}` 返回 `422`。

## 内部存储形状

```python
memory_store.users: dict[str, UserStored]
memory_store.books: dict[str, dict[str, BookStored]]
```

含义是：

```text
users:
  用户 ID 字符串 -> UserStored

books:
  用户 ID 字符串 -> 当前用户自己的书单
      书本 ID 字符串 -> BookStored
```

这个形状让归属检查变成很普通的一步：先取 `books[current_user.id]`，再取这本用户自己的书。查不到时，不管是 ID 不存在还是书属于别人，都返回同一个 `404`，避免泄露别人的书本 ID。

## 从 TypeScript / Node 的角度理解

TypeScript 的 interface 通常在编译期约束对象形状，运行时不会自动清洗、转换或校验 JSON。Pydantic 模型则是运行时边界：

```ts
interface BookCreate {
  title: string;
  author: string;
  status?: "want" | "reading" | "finished";
}
```

对应 Python：

```python
class BookCreate(BookBase):
    title: BookTitle
    author: BookAuthor
    status: BookStatus = "want"
```

区别在于 FastAPI 收到 JSON 后，会真的执行 Pydantic 校验和转换；非法请求在进入路由函数前就被拦下。路由里的 `payload` 已经是 `BookCreate`，不是 `any`，也不是原始 JSON 字典。

## 建议阅读顺序

1. `app/models.py`：先看每个边界分别是什么类型。
2. `app/storage.py`：看数据最终存在什么容器里。
3. `app/security.py`：看密码和 JWT 的字符串转换。
4. `app/dependencies.py`：看请求头如何变成 `CurrentUser`。
5. `app/routers/users.py`：注册、登录、当前用户。
6. `app/routers/books.py`：书本 CRUD、归属检查和 PATCH 合并。
7. `app/main.py`：路由最终如何挂载成应用。

## 刻意保持简单的地方

- 没有数据库，重启即清空。
- 没有用户名索引，登录按用户名线性查找；这是为了优先看懂存储形状。
- JWT 密钥每次启动重新生成，旧 token 重启后失效。
- 额外字段使用 `extra="forbid"`，因此客户端提交 `id` 或 `owner_id` 会得到 `422`。这是学习计划允许的两种设计选择之一。
- 按计划不提供测试文件；本项目以阅读和 `/docs` 手动调用为主。
