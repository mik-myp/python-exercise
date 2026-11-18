# Memory：内存版书架后端练习

最近更新：2026-11-18

本目录是学习者从零实现 FastAPI 内存版 v1 的位置。接口和模型以[内存版设计](DESIGN.md)及[共同接口契约](../API.md)为准；实际学习进度见[学习背景](../../../学习背景.md)。

这里可以运行学习脚本；真实服务的启动命令随学习者实现应用入口后补入。

## 目录入口

- [项目协作约定](AGENTS.md)：学习者与 AI 的分工及检查方式。
- `practice/`：独立练习作答，使用与对应笔记一致的两位编号，如 `08_dependency_value.py`；具体入口见下表。
- `pyproject.toml`、`uv.lock`、`.python-version`：保留的 Python 环境配置。

从仓库根目录进入 `fastapi-exercise/backend/memory/` 后执行 `uv sync --locked`，再按笔记运行示例或练习。前端 Mock 可独立运行，见[启动说明](../../frontend/README.md)。

## 运行演示应用

1. 在 Memory v1 目录执行该篇的启动命令。例如，`dependency_demo:app` 表示导入 `dependency_demo` 模块中的 `app`，`--app-dir practice` 指定从 `practice/` 查找模块。
2. 等服务开始监听 `127.0.0.1:8001`，在另一个终端执行该篇的请求命令。`curl -i` 显示状态行、响应头和正文，`-H` 设置请求头。依赖和路由的日志显示在启动服务的终端。
3. 观察完毕，在服务端终端按 `Ctrl+C` 停止服务，再启动下一份演示。

[Uvicorn 0.54.0：应用入口与监听设置](https://github.com/Kludex/uvicorn/blob/0.54.0/docs/settings.md#application)

## 学习笔记

顺读先看 01～02 的密码验证与失败判断，再看 03～06 的令牌、到期、用户身份和密钥配置；07 开始把令牌接到 HTTP 请求，08～10 连接请求输入、依赖、路由参数与失败响应，11 手写 Bearer 凭证提取，12 对照 `HTTPBearer` 的凭证对象，13 用子依赖串起调用与传值，14 接入 JWT 验证并将令牌失败转换为 401，15 用当前用户依赖连接用户查找与路由。16 转入正式应用入口与健康检查，补上查询参数模型及未知参数的拒绝。回查可直接按下表进入；练习和作答入口见对应笔记，已完成内容不因笔记更新而默认重做。笔记中的演示应用不代表正式业务接口已实现。

| 笔记 | 内容 | 对应作答 |
|---|---|---|
| [01：密码哈希与验证](笔记/01-密码哈希与验证.md) | 注册、登录、随机盐与 `pwdlib` 的基本用法 | [01_password_hash.py](practice/01_password_hash.py) |
| [02：假哈希与登录失败](笔记/02-假哈希与登录失败.md) | 登录失败的时间差、假哈希与登录判断 | [02_dummy_hash.py](practice/02_dummy_hash.py) |
| [03：JWT 签名与密钥](笔记/03-JWT签名与密钥.md) | 令牌、签名验证、密钥泄露与更换 | [03_jwt_signature.py](practice/03_jwt_signature.py) |
| [04：JWT 过期时间与必填字段](笔记/04-JWT过期时间与必填字段.md) | 到期时刻、缺少 `exp`、标准字段与应用约定 | [04_jwt_expiration.py](practice/04_jwt_expiration.py) |
| [05：JWT 主体与当前用户](笔记/05-JWT主体与当前用户.md) | 从验证后的 `sub` 查用户，观察用户消失后的结果 | [05_jwt_subject.py](practice/05_jwt_subject.py) |
| [06：从环境变量读取签名密钥](笔记/06-从环境变量读取签名密钥.md) | 稳定的 `SECRET_KEY`、启动时读取与缺失报错 | [06_secret_key_config.py](practice/06_secret_key_config.py) |
| [07：Bearer 请求头](笔记/07-Bearer请求头.md) | 请求头传递令牌，区分凭证提取、JWT 验证与用户查找 | 对话判断，无代码文件 |
| [08：依赖返回值与路由参数](笔记/08-依赖返回值与路由参数.md) | `Depends` 的调用与传值机制、类型注解的边界 | [08_dependency_value.py](practice/08_dependency_value.py) |
| [09：依赖读取请求头](笔记/09-依赖读取请求头.md) | `Header()` 提取请求头，有输入与缺少输入时的传值 | [09_header_value.py](practice/09_header_value.py) |
| [10：依赖拒绝请求与 HTTPException](笔记/10-依赖拒绝请求与HTTPException.md) | 依赖抛出异常后停止正常调用，返回错误状态、正文与认证响应头 | [10_header_required.py](practice/10_header_required.py) |
| [11：手写 Bearer 凭证提取](笔记/11-手写Bearer凭证提取.md) | 拆分认证方式与凭证，判断提取条件并保留令牌内容 | [11_bearer_token.py](practice/11_bearer_token.py) |
| [12：HTTPBearer 与凭证对象](笔记/12-HTTPBearer与凭证对象.md) | 用框架提取认证信息，区分凭证对象、令牌字符串与 JWT 验证 | [12_bearer_credentials.py](practice/12_bearer_credentials.py) |
| [13：依赖也可以有依赖](笔记/13-依赖也可以有依赖.md) | 用中间依赖处理上一步的返回值，观察依赖链正常传值与异常中断 | [13_bearer_dependency_chain.py](practice/13_bearer_dependency_chain.py) |
| [14：JWT 验证失败转为 401](笔记/14-JWT验证失败转为401.md) | 在认证依赖中验证 JWT，捕获令牌异常并转换为 HTTP 错误响应 | [14_jwt_dependency.py](practice/14_jwt_dependency.py) |
| [15：当前用户依赖](笔记/15-当前用户依赖.md) | 用验证后的主体查用户并向路由提供记录。[三种 401 的失败位置](笔记/15-当前用户依赖.md#三种失败分别停在哪里) | [15_current_user_dependency.py](practice/15_current_user_dependency.py) |
| [16：正式应用入口与查询参数](笔记/16-正式应用入口与查询参数.md) | 建立 v1 健康检查，用查询参数模型拒绝接口未声明的输入 | 正式项目 `main.py`，由学习者新建 |

编号按笔记对应，不因第 07 篇无代码而前移；正式项目代码使用正常模块名，不添加笔记编号。各篇练习要求与观察步骤仍在笔记中，`practice/` 保存学习者作答。
