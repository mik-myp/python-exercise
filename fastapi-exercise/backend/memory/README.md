# Memory v1：内存版书架后端

最近更新：2026-11-23

FastAPI 内存版分层参考基线，接口与模型遵循 [v1 设计](DESIGN.md) 与 [共同接口契约](../API.md)。

## 目录结构

```text
memory/
├── app/
│   ├── __init__.py      # create_app() 工厂与中间件/路由装配
│   ├── config.py        # 环境变量配置（缺少 SECRET_KEY 启动即失败）
│   ├── schemas.py       # Pydantic 请求、响应与内部存储模型
│   ├── security.py      # Argon2 密码哈希、假哈希与 HS256 JWT
│   ├── store.py         # 进程内 MemoryStore（重启清空）
│   ├── deps.py          # Bearer 提取 → JWT 验签 → 当前用户依赖链
│   ├── errors.py        # 统一 401 构造与 422 脱敏处理器
│   └── routers/         # health / auth / entries 路由
├── main.py              # ASGI 启动入口
├── tests/               # pytest 核心接口与边界测试
├── practice/            # 与笔记一一对应的 14 个独立演示脚本
└── 笔记/                # 16 篇分主题学习笔记
```

## 运行与测试

```bash
cd fastapi-exercise/backend/memory
uv sync

# 运行全部测试
uv run pytest -v

# 启动本地服务（默认监听 127.0.0.1:8001；HS256 密钥建议至少 32 字节）
SECRET_KEY="dev-local-secret-key-at-least-32-bytes" uv run uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

演示前端可独立运行或连接本服务，见 [前端说明](../../frontend/README.md)。运行 `practice/` 演示应用时使用 `--app-dir practice`（如 `uv run uvicorn 08_dependency_value:app --app-dir practice --port 8001`）。

## 学习笔记

| 笔记 | 主题 | 对应代码 |
|---|---|---|
| [01：密码哈希与验证](笔记/01-密码哈希与验证.md) | Argon2 随机盐哈希与 `verify()` | [01_password_hash.py](practice/01_password_hash.py) |
| [02：假哈希与登录失败](笔记/02-假哈希与登录失败.md) | 计时差异、假哈希与统一 401 | [02_dummy_hash.py](practice/02_dummy_hash.py) |
| [03：JWT 签名与密钥](笔记/03-JWT签名与密钥.md) | JWT 结构、HS256 验签与密钥轮换 | [03_jwt_signature.py](practice/03_jwt_signature.py) |
| [04：JWT 过期时间与必填字段](笔记/04-JWT过期时间与必填字段.md) | `exp`、`expires_in` 与 `require` 校验 | [04_jwt_expiration.py](practice/04_jwt_expiration.py) |
| [05：JWT 主体与当前用户](笔记/05-JWT主体与当前用户.md) | 从 `sub` 查用户与重启失效边界 | [05_jwt_subject.py](practice/05_jwt_subject.py) |
| [06：从环境变量读取签名密钥](笔记/06-从环境变量读取签名密钥.md) | 启动读取 `SECRET_KEY` 与快速失败 | [06_secret_key_config.py](practice/06_secret_key_config.py) |
| [07：Bearer 请求头](笔记/07-Bearer请求头.md) | `Authorization: Bearer` 与四段认证链路 | 概念篇 |
| [08：依赖返回值与路由参数](笔记/08-依赖返回值与路由参数.md) | `Depends` 调用与传值机制 | [08_dependency_value.py](practice/08_dependency_value.py) |
| [09：依赖读取请求头](笔记/09-依赖读取请求头.md) | `Header()` 在依赖中提取请求头 | [09_header_value.py](practice/09_header_value.py) |
| [10：依赖拒绝请求与 HTTPException](笔记/10-依赖拒绝请求与HTTPException.md) | 依赖抛异常短路与 `WWW-Authenticate` | [10_header_required.py](practice/10_header_required.py) |
| [11：手写 Bearer 凭证提取](笔记/11-手写Bearer凭证提取.md) | 手写拆分认证方案与令牌 | [11_bearer_token.py](practice/11_bearer_token.py) |
| [12：HTTPBearer 与凭证对象](笔记/12-HTTPBearer与凭证对象.md) | `HTTPBearer` 与 `OAuth2PasswordBearer` 对照 | [12_bearer_credentials.py](practice/12_bearer_credentials.py) |
| [13：依赖也可以有依赖](笔记/13-依赖也可以有依赖.md) | 子依赖链传值与异常中断 | [13_bearer_dependency_chain.py](practice/13_bearer_dependency_chain.py) |
| [14：JWT 验证失败转为 401](笔记/14-JWT验证失败转为401.md) | 捕获 `InvalidTokenError` 转统一 401 | [14_jwt_dependency.py](practice/14_jwt_dependency.py) |
| [15：当前用户依赖](笔记/15-当前用户依赖.md) | 串联 `get_current_user` 与三种 401 停点 | [15_current_user_dependency.py](practice/15_current_user_dependency.py) |
| [16：正式应用入口与查询参数](笔记/16-正式应用入口与查询参数.md) | 应用装配与 `NoQuery` 拒绝未知查询参数 | [app/](app/) / [main.py](main.py) |
