# 注册与登录：详细案例

[返回错题速查](../MISTAKES.md) · [模型背景与记录说明](README.md)

先读每条的重点；需要回顾时展开案例。折叠不可用的编辑器中，可按编号搜索。模拟错例和真实报错的区别见[阅读说明](README.md)。

## 模型与输入（01–07）

<a id="mistake-01"></a>

### 01. 类型标注与实际存储的数据不一致

**先记住：** 类型标注不会转换数据；存入和读取时要使用同一种表示。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 第一轮注册。希望用字典保存用户，登录时按用户名取出记录，然后读取 ID 和密码哈希。最早的书单实现也出现过“声明存模型，实际存字典”的问题。

**模拟错误案例（根据上下文构造）：**

```python
from uuid import UUID, uuid4

from pydantic import BaseModel

class UserStored(BaseModel):
    id: UUID
    username: str
    hashed_password: str

users_dict: dict[str, UserStored] = {}

# 上面的类型标注不会把这个普通字典转换成 UserStored。
users_dict["alice"] = {
    "id": uuid4(),
    "username": "alice",
    "hashed_password": "demo-hash",
}

saved_user = users_dict["alice"]
saved_user.hashed_password  # 这里实际拿到的是 dict，不能这样读取。
```

**模拟触发与预期现象：** 保存 `"alice"` 的记录成功后，最后一行读取哈希时发生 `AttributeError`，原因是外层值为 `dict`。示例故意没有调用密码验证，避免占位哈希带来另一个无关错误。

**排查提醒：** 错误可能在登录读取字段时才暴露，但根源是注册时保存了不符合标注的数据。

**根因：** `dict[str, UserStored]` 是类型声明，不是赋值时的转换器。Python 不会因为这个声明，就把右侧的 `{...}` 自动调用 `UserStored(...)` 进行转换。

**当前改法：** 显式构造存储模型，再放进字典：

```python
user_store = UserStored(
    id=user_id,
    username=user.username,
    hashed_password=hashed_password,
)
users_dict[user.username] = user_store
```

此时 `users_dict["alice"]` 才是 `UserStored`，能用 `.username` 等属性访问。

**以后回看时记住：** 集合的类型标注、实际放进去的值、读取值的方式必须一致。如果决定统一存普通字典，也可以，但声明和读取方式都要一起改。这条讨论的是“存入时的类型”；[第 07 条](registration-login.md#mistake-07)讨论的是“读取后又转成字典”。

**状态：** 已按代码阅读确认修正，当前注册先构造 `user_store`，再保存模型。

</details>

[返回速查](../MISTAKES.md#mistake-01)

---

<a id="mistake-02"></a>

### 02. 使用 `UserCreate.username` 作为路由参数类型

**先记住：** 参数类型写 `UserCreate`，取值时才写 `user.username`。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 编写注册接口时，想复用 `UserCreate` 中用户名字段的类型和约束，于是把模型字段写进了路由参数的类型位置。

**先前记录的错误表达式：**

```python
username: Annotated[UserCreate.username, Body(min_length=1, max_length=50)]
```

**模拟错误案例，补全这个表达式所处的位置：**

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel

app = FastAPI()

class UserCreate(BaseModel):
    username: str
    password: str

@app.post("/register")
async def register(
    username: Annotated[UserCreate.username, Body(min_length=1, max_length=50)],
):
    return {"username": username}
```

**模拟触发：** 加载这段模块代码就会求值注解中的 `UserCreate.username`；不需要先发送注册请求。示例不启用延迟求值注解，以对应本项目当时的写法。

**根因：** 混淆了三件事：

- `UserCreate`：模型类，可以作为请求体类型。
- `str`：`username` 这个字段声明的类型。
- `user.username`：创建或解析出一个模型实例后，读取到的实际字符串。

类型注解需要表达“接收什么类型”，不是从模型类上取一个用户名值。

**当前改法：**

```python
@app.post("/register", response_model=UserPublic, status_code=201)
async def register(user: UserCreate):
    await exist_user(user.username)
    # 后续计算密码哈希、构造存储模型。
```

由 FastAPI 使用 `UserCreate` 解析请求体；长度等规则写在该模型的字段声明中。进入函数后，`user` 是实例，才使用 `user.username`。

**以后回看时记住：** 在参数冒号后写模型类，在函数体里通过实例读字段。不要为了复用一个字段的约束，把 `模型类.字段名` 当成类型。

**状态：** 已按代码阅读确认修正，当前注册接收 `user: UserCreate`。

</details>

[返回速查](../MISTAKES.md#mistake-02)

---

<a id="mistake-03"></a>

### 03. 把字典直接作为模型构造的位置参数

**先记住：** 构造普通模型用具名字段或 `**data`；校验字典可用 `model_validate`。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 注册时已经有用户 ID、用户名、密码哈希，准备把这些值组织成 `UserStored`，或者组织成返回给客户端的 `UserPublic`。

**模拟错误案例（根据上下文构造）：**

```python
from uuid import UUID, uuid4

from pydantic import BaseModel

class UserStored(BaseModel):
    id: UUID
    username: str
    hashed_password: str

user_id = uuid4()
user_store = UserStored({
    "id": user_id,
    "username": "alice",
    "hashed_password": "demo-hash",
})
```

**预期现象：** 调用构造方法时发生 `TypeError`，提示位置参数不被接受；具体报错文案随版本而异。此时还没有进入各个字段的正常校验。

**根因：** 花括号创建的是一个字典，`UserStored({...})` 把整个字典当作“第一个位置参数”。普通 Pydantic `BaseModel` 构造方法通过 `**data` 接收具名字段，不会把这个位置参数自动拆开。

**正确写法：** 根据已有数据的形式选择：

```python
UserPublic(id=user_id, username="alice")

data = {"id": user_id, "username": "alice"}
UserPublic(**data)
UserPublic.model_validate(data)
```

`UserPublic(**data)` 中的 `**` 才负责展开字典，相当于把其中的键值分别作为 `id=...`、`username=...` 传入。`UserPublic(data)` 没有这个步骤。

`model_validate(data)` 是另一个方法，其参数就是待校验对象，所以允许这样传入整个字典。这不与构造方法的要求矛盾。

**以后回看时记住：** 不能根据“都是创建模型”来推断调用方式；先看具体方法签名。Python 位置参数与关键字参数的通用规则见[第 20 条](concepts.md#mistake-20)。

**状态：** 已按代码阅读确认修正，当前模型构造使用关键字参数。

</details>

[返回速查](../MISTAKES.md#mistake-03)

---

<a id="mistake-04"></a>

### 04. 字符串只声明类型，没有设置业务约束

**先记住：** `str` 只表达类型，不能替代非空、长度和去空白规则。

*已按代码阅读确认修正 · 注册场景 2026-10-14，书本场景 2026-10-15 再次复查*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 第一轮注册已经能接收用户名和密码，但还需要满足本项目约定：用户名处理后长度 1～50；密码长度 8～128。

**模拟错误案例（根据上下文构造）：**

```python
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

user = UserCreate(username="   ", password="abc")
print(user.model_dump())
```

**模拟输入与预期结果：** 输入三个空格的用户名和三个字符的密码，模型仍能构造，打印结果为 `{'username': '   ', 'password': 'abc'}`。这里的错误表现是“非法业务输入没有被拒绝”，不是程序抛异常。例中的密码只是演示长度的假数据。

**为什么这不够：** `""` 和 `"   "` 都是字符串，`"abc"` 也是字符串。只声明 `str`，无法表达“用户名不能为空”“密码至少 8 个字符”。仅靠这两个类型声明，不会拒绝上述不符合约定的值。

**当前改法：**

```python
class UserBase(BaseModel):
    username: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
    ]

class UserCreate(UserBase):
    password: Annotated[str, Field(min_length=8, max_length=128)]
```

**规则如何生效：** 用户名先处理两端空白，再按处理后的结果检查长度。`"  alice  "` 得到 `"alice"`，纯空白用户名处理后为空，不能满足最小长度。密码只检查长度，保留输入原值。

**以后回看时记住：** “是什么类型”和“哪些值合法”是两个问题。这里记录的是未实现本项目约定，并不是所有 API 的字符串都必须设置同样的长度。

**状态：** 已按代码阅读确认修正，当前输入模型中包含这些约束。

</details>

<details>
<summary>2026-10-15 第三轮复查：去掉长度限制时，也丢掉了非空校验</summary>

**背景与位置：** 用户按第三轮意见调整书名、作者模型。此前审查对上限的要求已撤回，具体长度上限是可选设计，但练习计划明确要求非空。本条沿用“字符串缺少业务约束”的同类问题，不新增重复编号。

**此次读取的真实代码（main.py，BookBase）：**

```python
class BookBase(BaseModel):
    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
        ),
    ]
    author: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
        ),
    ]
    status: Annotated[Literal["want", "reading", "finished"], Field()] = "want"
```

**具体输入与静态推导：** `{"title":"","author":"张三"}` 或 `{"title":"Python","author":""}` 会通过请求字段校验。`{"title":"   ","author":"张三"}` 中的书名先被去空白变成 `""`，同样没有最小长度规则拒绝它。对空书单，这些输入还能通过当前查重并进入保存流程；状态使用默认 `want`。此处没有发送请求或执行模型。

**根因：** `strip_whitespace=True` 只改变内容，不保证处理结果还有字符。字符串类型也接受空字符串。去掉可选上限时，需要保留计划明确要求的非空校验。

**建议改法，尚未采用：** 两个字段都在现有 `StringConstraints` 中补回 `min_length=1`；长度上限不作强制要求。这样空字符串会被拒绝，当前主动选择的去空白处理也能与非空校验一起工作。

**实际修正：** 待用户下次修改后核对。本次没有改动业务代码。**状态：书本场景待修改；原注册场景的历史修正保留。**

</details>

<details>
<summary>2026-10-15 再次复查：书名和作者补回 min_length=1，已修正</summary>

**实际修正代码，main.py 的 BookBase：**

```python
title: Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
author: Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
```

**修正说明：** 两个字段都先去掉两端空白，再检查至少有一个字符。因此 `""` 或去空白后成为 `""` 的输入会被字段校验拒绝。状态枚举与默认值也仍保留，没有因本次修改丢失。

**状态：已按代码阅读确认书本场景修正（2026-10-15）。** 原错误代码保留；没有执行模型或接口请求。

</details>

[返回速查](../MISTAKES.md#mistake-04)

---

<a id="mistake-05"></a>

### 05. 只在查重函数的局部变量中去掉空白

**先记住：** 函数里的局部赋值不会修改调用方；查询和保存必须使用同一个值。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 注册前调用 `exist_user()` 检查用户名重复。希望 `"alice"` 与 `"  alice  "` 视为同一个用户名。

**模拟错误案例（根据上下文构造）：**

```python
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str  # 模拟尚未加去空白规则的旧模型。

users_dict: dict[str, UserCreate] = {}

# 为突出局部变量问题，这个模拟使用同步辅助函数。
def exist_user(username: str):
    username = username.strip()
    if users_dict.get(username):
        raise ValueError("用户名已存在")

def register_example(raw_username: str):
    user = UserCreate(username=raw_username)
    exist_user(user.username)
    users_dict[user.username] = user

register_example("  alice  ")
register_example("alice")
print(list(users_dict))
```

**模拟预期结果：** 得到 `['  alice  ', 'alice']`，两次注册都没有在模拟的查重逻辑处被拦下。`ValueError` 只是替代接口的业务异常，问题与异常类型、`async` 无关。此例省略密码和 ID，让查询键与保存键的差异直接可见。

**以原模型没有去空白规则为前提，执行过程是：**

1. 第一次注册输入 `"  alice  "`。
2. 查重函数只查询 `"alice"`，发现没有记录。
3. 回到注册函数，`user.username` 仍是 `"  alice  "`，于是保存到带空白的键下面。
4. 再注册 `"alice"`，查询不带空白的键，仍查不到第一次记录；两种输入没有按约定合并成同一个账号名称。

**根因：** `username = username.strip()` 让函数内部的局部名称指向一个新字符串，不会修改调用方模型的 `user.username`。函数接收到字符串，不等于获得了修改调用方字段的能力。

**当前改法：** 在输入模型中统一处理：

```python
username: Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]
```

这样进入注册函数时，`user.username` 就已经是处理后的值，查重、保存的字典键、存储模型中的用户名和公开响应可以保持一致。

**以后回看时记住：** 一次处理后的值，要沿着后面的流程一直使用。不能查询时用处理后的值，写入时又用原始值。密码不做同样处理。

**状态：** 已按代码阅读确认修正，`exist_user()` 当前直接查询传入值，规范化由输入模型完成。

</details>

[返回速查](../MISTAKES.md#mistake-05)

---

<a id="mistake-06"></a>

### 06. 注册和登录对用户名的处理不一致

**先记住：** 注册模型的规则不会自动应用到登录表单，两边需要保持一致。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 注册已使用带去空白规则的 `UserCreate`，第二轮登录改用 `OAuth2PasswordRequestForm` 接收表单。

**模拟错误案例（根据上下文构造）：**

```python
# 仅模拟注册后的存储和登录表单中的用户名值，省略表单解析。
users_dict = {"alice": {"username": "alice", "hashed_password": "demo-hash"}}
form_username = "  alice  "

user_store = users_dict.get(form_username)  # 错误：没有按注册规则去空白。
print(user_store)

if user_store is None:
    print("用户名或密码错误")
```

**模拟预期结果：** 先打印 `None`，再打印“用户名或密码错误”。这个结果发生在密码验证之前，因此不需要真实密码哈希就能说明“注册能用这个名字、登录却查不到”的原因。实际路由中的对应值是 `form_data.username`。

**触发示例：** 注册提交 `"  alice  "`，模型把它保存成 `"alice"`。登录又提交 `"  alice  "`，上面的查询会查找带空白的键，得到 `None`，随后被当成用户名或密码错误。密码即使正确，也无法通过登录。

**根因：** 注册和登录是两次独立请求，输入对象也不同。`UserCreate` 的规则只作用于使用它解析的数据，不会自动传播到 `OAuth2PasswordRequestForm`。

**当前改法：**

```python
user_store = users_dict.get(form_data.username.strip())
```

这里只对用户名做相同的去空白处理。密码传给验证函数时保留原值；注册和登录擅自对密码采用不同处理，会改变用户实际设置的凭证。

**以后回看时记住：** 查找同一业务标识的所有入口，必须遵循相同规则。[第 05 条](registration-login.md#mistake-05)是同一个注册流程内部不一致，这一条是注册与登录两个入口之间不一致。

**状态：** 已按代码阅读确认修正，当前登录查询使用 `.strip()`。

</details>

[返回速查](../MISTAKES.md#mistake-06)

---

<a id="mistake-07"></a>

### 07. 调用 `model_dump()` 后仍用点号访问字段

**先记住：** `model_dump()` 得到字典，之后要用 `["id"]`，或直接读取原模型。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 第二轮登录。已经从内存取出用户，想从中读取 ID 和用户名放进 JWT；为了查看或组织字段，先调用了 `model_dump()`。

**当时提供的输出和报错，去除真实值后为：**

```text
{'username': 'string', 'id': UUID('...'), 'hashed_password': '<哈希已省略>'}
AttributeError: 'dict' object has no attribute 'id'
```

**模拟错误案例（保留原提问中的访问错误）：**

```python
from uuid import UUID, uuid4

from pydantic import BaseModel

class UserStored(BaseModel):
    id: UUID
    username: str
    hashed_password: str

user_store = UserStored(id=uuid4(), username="alice", hashed_password="demo-hash")
user_store_info = user_store.model_dump()
print(user_store_info)

data = {
    "sub": {
        "id": user_store_info.id,              # 在这里就会报属性访问错误。
        "username": user_store_info.username,
    }
}
```

**模拟触发与预期现象：** 字典能正常打印，随后在求值 `user_store_info.id` 时抛出与原提问同类的 `AttributeError`。这个案例尚未调用 JWT 编码，所以不是 JWT 库导致此处失败。

**当时容易困惑的地方：** 控制台明明能看到 `id`，为什么还说没有 `id`？因为它有的是名为 `"id"` 的**字典键**，不是名为 `id` 的**对象属性**。里面打印出 `UUID(...)`，也不改变外层是字典这一事实。

**正确读取方式：**

```python
user_store.id                 # 模型属性
user_store_info["id"]        # 字典键
```

**当前选择：** 直接从 `UserStored` 读需要的字段，签发令牌使用 `user_store.username`，没有必要先转字典。上面把字典放入 `sub` 的问题是另一层错误，见[第 08 条](registration-login.md#mistake-08)；改成 `["id"]` 只能修复此处的属性访问。

**以后回看时记住：** 追踪变量的类型变化：`UserStored → model_dump() → dict`。变量名字带不带 `info` 不决定访问方式。

**状态：** 已按代码阅读确认修正，当前登录没有这次多余转换。

</details>

[返回速查](../MISTAKES.md#mistake-07)

---

## 登录与 JWT（08–13）

<a id="mistake-08"></a>

### 08. 把对象字典放进 JWT 的 `sub`

**先记住：** `sub` 使用字符串标识；解码不会恢复自己的 Pydantic 模型。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 希望在登录时把用户身份放进 JWT，查询当前用户时再从 JWT 中取出它。

**模拟错误案例（根据上下文构造）：**

```python
import secrets

import jwt

key = secrets.token_hex(32)  # 模拟案例自己的临时密钥。
data = {"sub": {"id": "demo-user-id", "username": "alice"}}
token = jwt.encode(data, key, algorithm="HS256")
jwt.decode(token, key, algorithms=["HS256"])  # sub 是字典，不是字符串。
```

**模拟案例 A 的预期现象：** 当前默认验证规则会拒绝字典类型的 `sub`。这里特意用字符串 `"demo-user-id"`，排除 UUID 序列化的干扰，聚焦声明类型问题。示例省略 `exp`，也没有要求它存在，避免与[第 10 条](registration-login.md#mistake-10)混在一起。

**模拟案例 B：即使只把解码结果当作普通数据读取，也不能自动获得模型属性。**

```python
# 手工模拟一个嵌套字典，单独说明读取方式，不调用 JWT 验证。
payload = {"user_info": {"id": "demo-user-id", "username": "alice"}}
user_sub_info = payload["user_info"]
username = user_sub_info.username  # 预期 AttributeError。
```

这里故意改用自定义的 `user_info`，说明“字典用属性访问”是独立问题，不依赖 `sub` 的标准类型规则。若只想从此例的字典读取，应使用 `user_sub_info["username"]`。

**这里混在一起的三个问题：**

1. JWT 的标准 `sub` 声明用于表示主体，值应为字符串；不是用来存整个用户对象的任意容器。当前 PyJWT 会在验证该声明时检查其类型。
2. 如果其中的 `user_id` 还是 Python UUID，直接作为普通嵌套值还涉及 JSON 序列化问题，不能指望任意 Python 对象都能直接写进 JWT。
3. 即使换到一个允许存对象的自定义声明中，解码得到的嵌套 JSON 对象也会是字典，不会自动还原成 `UserStored`，仍不能直接 `.username`。

具体先在哪一步失败，取决于当时还保留了哪些写法；不要把这三个原因都理解成同一个错误日志。

**当时采用的改法：** 只放用户名字符串，并用它查询内存：

```python
access_token = create_access_token({"sub": user_store.username})

# 解析并验证令牌后
username = payload.get("sub")
user = users_dict.get(username)
```

**当时选择可用的原因：** 那版用户名唯一、没有改名功能，且 `users_dict` 用用户名作键，签发与查找使用了同一个标识。

早先方案建议用用户 ID，这也是合理选择；不能把“没有采用建议的 ID”记成错误。如果未来使用 `str(user_store.id)` 作 `sub`，查询用户的结构或逻辑也要改为按 ID 查找，不能只改签发端。

**以后回看时记住：** 签发时写入什么身份标识，验证后就用同一种标识查询。`sub` 是标识，不需要携带整个用户模型。

**状态：** 当时的用户名方案已按代码阅读确认可用。2026-11-04 学习者确认并授权采用历史计划的用户 UUID 口径，当前 `users_dict` 按用户 ID 建键，`sub` 保存用户 ID；注册和登录仍按用户名查找，已用一次性接口验证身份与书籍归属。声明类型和解码行为可查 [PyJWT API 文档](https://pyjwt.readthedocs.io/en/stable/api.html#jwt.types.Options.verify_sub)。

</details>

[返回速查](../MISTAKES.md#mistake-08)

---

<a id="mistake-09"></a>

### 09. JWT 过期字段写成 `expire`，值使用 `timedelta`

**先记住：** 键名是 `exp`，值表示到期时刻；`timedelta` 只表示时长。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 创建访问令牌，希望它在登录成功 30 分钟后失效。

**先前记录的错误表达式：**

```python
to_encode.update({"expire": timedelta(minutes=30)})
```

**模拟案例 A：直接把时长交给编码器。**

```python
import secrets
from datetime import timedelta

import jwt

key = secrets.token_hex(32)
to_encode = {"sub": "alice", "expire": timedelta(minutes=30)}
jwt.encode(to_encode, key, algorithm="HS256")
```

**预期现象：** 编码时发生与 JSON 序列化有关的 `TypeError`，因为 `timedelta` 不是这里可直接编码的值；令牌还没有签发成功。

**模拟案例 B：值变成数字，但键名仍然写错。**

```python
import secrets

import jwt

key = secrets.token_hex(32)
token = jwt.encode({"sub": "alice", "expire": 0}, key, algorithm="HS256")
payload = jwt.decode(token, key, algorithms=["HS256"])
print(payload)
```

**预期现象：** 这段不会把 `expire=0` 当成已过期而拒绝，得到的字典仍包含 `"expire": 0`。它既没有标准 `exp`，又没有配置要求 `exp` 存在，所以普通字段 `expire` 不起到设想中的到期校验作用。

**问题一：值的含义不对。** `timedelta(minutes=30)` 是“30 分钟这段时长”，没有表达从什么时候开始计时，也不是一个具体截止时间。PyJWT 的这次编码不会自动把它变成“现在加 30 分钟”；直接序列化这个值还会遇到类型问题。

**问题二：声明的名字不对。** PyJWT 识别标准过期声明 `exp`。即使把 `expire` 的值改成一个可序列化数字，`expire` 仍只是普通自定义字段，不会因此启用标准过期验证。

**当前改法：**

```python
expire = datetime.now(timezone.utc) + timedelta(minutes=30)
to_encode.update({"exp": expire})
```

例如当前时间为 10:00，加上 30 分钟得到的截止时刻是 10:30。PyJWT 会对标准 `exp` 中的 `datetime` 作相应转换，编码为时间戳；解码时再判断是否已经到期。见 [PyJWT 过期声明说明](https://pyjwt.readthedocs.io/en/stable/usage.html#expiration-time-claim-exp)。

**命名上的区别：** `expire` 是 Python 中自己起的局部变量名，可以继续用；`"exp"` 是 JWT 协议里的键名，需要使用规定名称。不是所有叫 `expire` 的代码都要改掉。

**以后回看时记住：** 明确区分“时长”“到期时刻”“JWT 声明名”。使用 UTC 时间计算截止时刻，签发和验证交给同一套规则。

**状态：** 已按代码阅读确认修正，当前使用 UTC 当前时间加时长，写入 `exp`。

</details>

[返回速查](../MISTAKES.md#mistake-09)

---

<a id="mistake-10"></a>

### 10. 验证过期时间，却未要求令牌一定包含它

**先记住：** 字段存在时检查它，与要求字段必须存在，是两项配置。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 第二轮检查令牌验证逻辑。本项目要求访问令牌必须同时包含 `sub` 和 `exp`，不是只有签名有效就够了。

**先前缺少要求声明存在的配置：**

```python
payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
```

**模拟错误案例：同一个合法签名、缺少过期声明的令牌。**

```python
import secrets

import jwt

key = secrets.token_hex(32)
token = jwt.encode({"sub": "alice"}, key, algorithm="HS256")  # 没有 exp。

# 旧配置：此处不会仅因为缺少 exp 而拒绝。
payload = jwt.decode(token, key, algorithms=["HS256"])
print(payload)  # 预期为 {'sub': 'alice'}。

# 修正对照：同一个 token，增加必需声明检查后应被拒绝。
jwt.decode(
    token,
    key,
    algorithms=["HS256"],
    options={"require": ["sub", "exp"]},
)
```

**预期现象：** 旧配置处能得到字典；增加 `require` 的调用因缺少 `exp` 产生缺少必需声明的异常。这里使用同一个随机密钥签发和验证，因此没有混入签名错误。

**为什么会漏掉：** 自己的签发函数已经写入 `exp`，正常登录得到的令牌也有这个字段，于是容易把“目前生成的令牌都有”当成“验证端会强制要求有”。但这是两个函数各自的责任。

**规则对比：**

| 令牌情况 | 只验证存在的过期声明 | 另外要求 `exp` 必须存在 |
| --- | --- | --- |
| 有 `exp` 且未过期 | 通过这一项检查 | 通过这一项检查 |
| 有 `exp` 且已过期 | 拒绝 | 拒绝 |
| 没有 `exp` | 不能仅据此拒绝 | 拒绝 |

这张表只讨论 `exp`；完整令牌还要通过签名、主体等其他检查。缺少 `exp` 不代表能绕过签名检查。

**当前改法：**

```python
payload = jwt.decode(
    token,
    SECRET_KEY,
    algorithms=[ALGORITHM],
    options={"require": ["sub", "exp"]},
)
```

`require` 要求这些声明存在，不是替代它们的内容验证。当前代码还在解码后检查 `sub` 是否为空，并查询用户是否实际存在。见 [PyJWT require 配置](https://pyjwt.readthedocs.io/en/stable/api.html#jwt.types.Options.require)。

**以后回看时记住：** 对每个必需声明分别问：“不存在怎么办？”和“存在但值不合法怎么办？” 签发端设置字段，不能代替验证端检查字段。

**状态：** 已按代码阅读确认修正，当前要求 `sub`、`exp`。

</details>

[返回速查](../MISTAKES.md#mistake-10)

---

<a id="mistake-11"></a>

### 11. 将所有身份验证失败都描述为“token 已过期”

**先记住：** 共用异常的文案要覆盖签名无效、用户不存在等不同原因。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** `get_current_user()` 创建一个 `HTTPException`，多个失败分支共用它。

**模拟错误案例（根据上下文构造）：**

```python
from fastapi import HTTPException

users_dict = {}
# 仅模拟“已经取得主体，接着查询用户”的阶段。
username_from_token = "alice"
credentials_exception = HTTPException(status_code=401, detail="token 已过期")

user = users_dict.get(username_from_token)
if user is None:
    raise credentials_exception
```

**模拟触发与预期现象：** 内存中没有 `alice`，失败原因是“用户不存在”，抛出的异常文案却是“token 已过期”。该例没有执行过期检查，足以说明共用文案不能代表所有原因。映射成接口响应时，客户端会看到误导性的 `detail`。

**为什么会误导：** 令牌被篡改导致签名失败、缺少 `sub` 或 `exp`、主体不合法、用户不存在，都不等于“已过期”。如果客户端刚拿到令牌就遇到这些问题，响应却说过期，会把排查方向带偏。

**当前改法：** 共用异常描述为“登录凭证无效或已过期”，覆盖这些身份验证失败。登录接口的用户名或密码不匹配，则使用“用户名或密码错误”。

**以后回看时记住：** 共用一个异常是可以的，但文案必须覆盖共用分支。没有准确区分原因时，不要把其中一种原因写成唯一结论。

**状态：** 已按代码阅读确认修正，当前认证依赖使用通用文案。

</details>

[返回速查](../MISTAKES.md#mistake-11)

---

<a id="mistake-12"></a>

### 12. `401` 响应遗漏认证响应头

**先记住：** 每个手动创建的异常各自配置，不会自动共享 `headers`。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 本项目约定：登录凭证错误、当前用户认证失败返回 `401`，并包含 `WWW-Authenticate: Bearer`。

**当时的修改过程：** 最初这两个位置均没有设置该响应头；之后修改了 `get_current_user()`，再次检查时发现 `login()` 中单独创建的异常仍没有补齐。

**模拟错误案例：只补齐其中一个异常。**

```python
from fastapi import HTTPException

# 模拟认证依赖中的异常，已经补上响应头。
credentials_error = HTTPException(
    status_code=401,
    detail="登录凭证无效或已过期",
    headers={"WWW-Authenticate": "Bearer"},
)

# 模拟登录函数中单独创建的异常，仍遗漏响应头。
login_error = HTTPException(status_code=401, detail="用户名或密码错误")

print(credentials_error.headers)  # 预期包含 WWW-Authenticate。
print(login_error.headers)        # 预期为 None。
```

这里直接查看两个异常对象的配置，不发送 HTTP 请求。可以看到它们不是一份共享配置；给上面的对象设置头，不会自动修改下面的对象。

**根因：** `login()` 和 `get_current_user()` 各自创建异常对象。给其中一个对象增加 `headers`，不会自动影响另一个对象，也不会成为所有 `401` 的全局默认配置。

**当前改法：** 两处按各自的文案分别设置，例如登录失败：

```python
raise HTTPException(
    status_code=401,
    detail="用户名或密码错误",
    headers={"WWW-Authenticate": "Bearer"},
)
```

**修正后的预期响应结构：** 状态码是 `401`，响应头中有 `WWW-Authenticate: Bearer`，响应体仍是 `{"detail": "用户名或密码错误"}`。响应头不会出现在这个 JSON 对象内部。

**以后回看时记住：** 修改了一个错误分支后，回看所有手动返回同类错误的位置。这个头是后端响应头；客户端发送令牌的请求头是 `Authorization`，详见[第 22 条](concepts.md#mistake-22)。

**状态：** 已按代码阅读确认两个分支都补齐。

</details>

[返回速查](../MISTAKES.md#mistake-12)

---

<a id="mistake-13"></a>

### 13. 直接使用教程中的公开签名密钥

**先记住：** 使用自己的秘密；同一实例签发和验证时共用同一份密钥。

*已按代码阅读确认修正 · 核对于 2026-10-14*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 参考 FastAPI 官方 JWT 教程编写登录代码，沿用了教程里的固定 `SECRET_KEY` 示例值。

**模拟错误案例：两个人都能拿到同一个公开示例值。**

```python
import jwt

# 纯演示占位值，模拟复制来的公开示例；不是项目真实密钥。
PUBLIC_EXAMPLE_KEY = "public-example-key-for-learning-only"

# 如果服务端直接采用这个公开值：
server_key = PUBLIC_EXAMPLE_KEY

# 知道同一个值的另一方也能签出声称自己是 alice 的令牌。
other_token = jwt.encode({"sub": "alice"}, PUBLIC_EXAMPLE_KEY, algorithm="HS256")
payload = jwt.decode(other_token, server_key, algorithms=["HS256"])
print(payload)  # 预期得到 {'sub': 'alice'}，签名本身无法区分签发者。
```

这个模拟只说明公开的 HS256 密钥不再是秘密，不模拟完整认证流程；真实项目还会检查 `exp`、用户是否存在等。签名校验通过不是程序异常，恰恰是这里想展示的问题：密钥公开后，其他人也能构造满足签名规则的数据。

**具体问题：** HS256 签名和验证都依赖这份秘密。教程中的值是公开信息，不能作为自己的签名秘密；能复制它的其他人也知道它。另外，本练习约定应用重启后重置内存用户和密钥。

**当前改法：** 在模块顶层生成一次，后续签发和验证共用它：

```python
SECRET_KEY = secrets.token_hex(32)
```

**一个容易引入的新问题：** 不要把 `secrets.token_hex(32)` 分别放进签发函数和验证函数中。那样签发时用一份新密钥、验证时又生成另一份，自己的令牌也无法通过签名验证。

当前是单进程内存练习，重启会重新生成密钥，之前的令牌失效符合本版约定。需要持久化或多进程部署时，应另行设计稳定、统一的密钥配置，不能直接照搬这个生命周期。

**以后回看时记住：** “不要使用公开示例值”与“同一运行实例签发和验证必须共用同一密钥”要同时满足。

**状态：** 已按代码阅读确认修正，当前模块顶层生成一次随机密钥；本文不保存密钥实际值。

</details>

[返回速查](../MISTAKES.md#mistake-13)

---

