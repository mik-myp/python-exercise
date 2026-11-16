# 02 · 共同接口契约

状态：**已确认的目标契约**；实际实现进度见[学习背景](../../学习背景.md)

最近更新：2026-11-16

本文中的所有路径都相对于所选版本的 API 根地址。具体版本的书架接口见 [v1](memory/DESIGN.md) 和 [v2](memory-sqlalchemy/DESIGN.md)。示例是目标协议约定，不代表服务已经实现。

## 1. 地址、数据格式与约定

| 项目 | v1 | v2 |
|---|---|---|
| 本地后端建议地址 | `http://127.0.0.1:8001` | `http://127.0.0.1:8002` |
| API 根路径 | `/api/v1` | `/api/v2` |
| 健康检查完整示例 | `GET http://127.0.0.1:8001/api/v1/health` | `GET http://127.0.0.1:8002/api/v2/health` |
| Swagger UI 建议地址 | `http://127.0.0.1:8001/docs` | `http://127.0.0.1:8002/docs` |

除 204 空响应外，API 正常响应与 API 错误响应均为 JSON；中间件或代理错误可能不是 JSON。请求体发送 `Content-Type: application/json`；请求无正文时无需发送。成功状态码以各接口说明为准。未列出的错误可包含中间件或代理产生的 5xx，前端应显示通用错误而不依赖错误正文。

- 字段名和路径大小写敏感；路径末尾以本文为准，客户端不依赖重定向。
- `id`、`entry_id`、`book_id`、`tag_id` 为服务端生成的 UUID 字符串。**路径中的 ID 按字符串查找**：不存在、格式不符合 UUID、或资源属于其他用户都返回 404，不为格式另设 422。
- `date` 用 `YYYY-MM-DD` 字符串；`datetime` 用带时区的 ISO 8601 字符串，例如 `2026-11-16T08:30:00Z`。服务端按 UTC 返回时间，客户端自行按需要转换展示。
- JSON 字段不能出现文档未声明的键；在所有 JSON 请求体（含空对象模型）中出现额外字段返回 422。查询参数以各接口表为准；未知查询参数也返回 422。请求体不得包含由服务端产生的 `id` 或 `user_id`。
- 字符串长度按 Unicode 字符数计算。`username`、`title`、`author`、`name` 在校验和比较前去掉两端空白；密码保留原样。具体上下限见模型表。
- 字符串的唯一比较按清理后的原值、大小写敏感；不额外折叠内部空格、做 Unicode 规范化或进行大小写归一化。
- 同一次请求同时出现多个错误时，不依赖先后顺序；本文列出的状态码以其他输入和认证条件均满足为前提。前端不应把一种错误当作另一种错误的优先级证明。

## 2. 认证与隔离

注册和登录无须 Bearer token；其他标记“需要”的接口要求：

```http
Authorization: Bearer <access_token>
```

身份由 token 验证后获得，服务端不接受请求体提供用户归属。缺少、无效或过期 token，以及 token 对应用户不存在，都返回 401 和 `WWW-Authenticate: Bearer`。资源属于其他用户时按不存在处理，返回 404。

建议使用短期 JWT（30 分钟），`sub` 保存该版用户 ID，`exp` 表示过期时间；v1/v2 使用各自独立的密钥与用户存储，互不接受对方签发的 token。`SECRET_KEY` 由各自环境变量提供，服务启动时缺失应明确失败，不随机静默重建密钥。v1 即使密钥不变，重启后用户存储被清空，旧 token 对应的用户也不存在。

注册只保存密码哈希，不保存原始密码；登录先按规范化用户名查找，再验证密码。用户名不存在时也执行一次与正常密码验证同类的假哈希验证，以减少可观察的时间差；不承诺它消除所有计时差异。两种登录失败均返回相同的 401 响应文本与认证头。实现前先讲清相关原理。

本项目的 `POST /auth/login` 是项目自有的 JSON 登录，不宣称实现 OAuth 2.0 授权服务器。`tokenUrl` 并非必须；若未来改用 `OAuth2PasswordBearer` 的 OAuth 文档声明，必须另行确认流程，并保持声明地址、请求体和实际路由一致。当前 OpenAPI 用 Bearer 安全方案表达 token 的使用即可。

## 3. 公共模型

### UserCreate

| 字段 | 类型 | 规则 |
|---|---|---|
| `username` | string | 必填；去两端空白后 1～50 字符；同版本内唯一 |
| `password` | string | 必填；原样保留，8～128 字符，不做 `strip` |

### LoginInput

| 字段 | 类型 | 规则 |
|---|---|---|
| `username` | string | 必填；去两端空白后 1～50 字符 |
| `password` | string | 必填；原样保留，8～128 字符 |

格式不满足时按 422 处理；格式合法但账号不存在或密码错误返回统一 401。因此客户端不要以状态判断用户名是否存在。

### UserPublic

```json
{"id":"11111111-1111-4111-8111-111111111111","username":"reader"}
```

只公开 `id` 与 `username`；不公开密码、密码哈希或 JWT 中的其他内部信息。

### AccessToken

```json
{"access_token":"<示例令牌>","token_type":"bearer","expires_in":1800}
```

`access_token` 是 JWT 字符串；`token_type` 固定为小写 `bearer`；`expires_in` 是该令牌的有效秒数（本方案 1800）。退出登录为前端删除当前版本本地凭证，不代表服务端主动撤销已签发 token。服务端不提供刷新、主动吊销或找回密码接口。

### 基础书目和状态

- `BookPublic` 的基础字段是 `title`、`author`；两版均有此二字段，v2 额外有 `book_id`。
- `title`：去两端空白后 1～200 字符；`author`：去两端空白后 1～100 字符。
- `status`：`"want"`（想读）、`"reading"`（在读）、`"finished"`（已读）；创建省略时默认 `"want"`。更新中可以省略，显式 `null` 无效。

## 4. 错误响应

业务错误示例：

```json
{"detail":"用户名或密码错误"}
```

校验错误示例（项目适配后保持这个形状）：

```json
{"detail":[{"loc":["body","status"],"msg":"不支持的阅读状态","type":"literal_error"}]}
```

- 业务错误的 `detail` 为面向用户的字符串；其具体文案可调整，客户端不要通过文案控制逻辑。
- 校验错误的 `detail` 为数组。每个元素包含 `loc`（字符串或整数数组，开头为 `body`、`query` 或 `path`）、`msg`（可显示的说明）、`type`（错误类型字符串）；可以有其他字段，前端应忽略未知字段。不同版本依赖导致 `msg` 和 `type` 文本变化时，不影响此契约。前端不要显示可能含敏感输入的其他诊断字段。
- 401 的 `detail` 也是字符串，另有 `WWW-Authenticate: Bearer`。
- 422 用于请求体、查询参数校验错误；404 资源不存在或不属于当前用户；409 业务唯一性或重复关联冲突。
- 设计为 204 的接口没有 JSON 正文；前端不可对此响应强制解析 JSON。
- 错误响应不返回原始密码、密码哈希、token、SQL 和内部异常堆栈。登录成功的令牌响应是返回 access token 的明确例外。

## 5. 公共接口

### GET `/health`

无需认证。

响应 200：

```json
{"status":"ok","version":"v1"}
```

v2 的 `version` 为 `"v2"`。此接口只说明应用能响应，**不保证**后续鉴权、数据库或其他操作一定成功。

### POST `/auth/register`

无需认证；请求体 `UserCreate`。

```json
{"username":"reader","password":"example-password"}
```

- 成功：201，响应体 `UserPublic`；不自动登录。
- 用户名已存在：409，`{"detail":"用户名已存在"}`。
- 字段或额外输入无效：422。

### POST `/auth/login`

无需认证；JSON 请求体 `LoginInput`。成功返回 200 `AccessToken`；账号不存在或密码错误返回统一 401；请求校验错误返回 422。

### GET `/users/me`

需要认证；成功返回 200 `UserPublic`；认证失败返回 401。

## 6. 前后端协作与安全边界

前端各版本保留各自的 token 和用户状态；请求只携带目标版本 token。切换、刷新和并发请求的具体规则见 [前端交接](../frontend/INTEGRATION.md)。本文不要求 token 在 localStorage 或其他具体介质中持久保存；实现时根据学习项目需要决定，并明确这是哪种存储。不要把 token、真实密码或密钥写进仓库、mock 固定数据、日志和文档。

## 核对资料

- [FastAPI：响应模型](https://fastapi.tiangolo.com/tutorial/response-model/)与[Bearer 安全工具](https://fastapi.tiangolo.com/reference/security/#fastapi.security.HTTPBearer)
- [FastAPI：异常处理](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [OAuth 2.0 安全最佳实践 RFC 9700 §2.4](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.4)：OAuth 密码授权模式不得用于新系统。本项目为学习项目自有登录，不把它表述成 OAuth 密码授权。
