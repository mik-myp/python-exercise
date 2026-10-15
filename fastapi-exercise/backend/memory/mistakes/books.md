# 书单问题：详细案例

[返回错题速查](../MISTAKES.md) · [阅读说明](README.md)

2026-10-15 最新静态复查：第三、第四轮按练习计划未发现剩余必改问题。**15、16、25 的更新查重、31 的不存在判断、32 的删除响应与缺失处理、33 的排序均已按代码阅读确认修正。** 27 为设计选择，28 为可选建议。旧现场与实际修正均保留，未运行接口或测试，未改动业务代码。

先读每条的重点；需要回顾时展开案例。折叠不可用的编辑器中，可按编号搜索。模拟错例和真实报错的区别见[阅读说明](README.md)。

<a id="mistake-14"></a>

## 14. 创建值、模型与查询使用的 ID 类型不一致

**先记住：** 模型、路径参数、字典键和生成值的类型需要一致。

*已按代码阅读确认修正 · 2026-10-15 用户决定采用 UUID 字符串，计划已同步*

**当前结论：** 用户选择 `str(uuid4())` 方案，书本 ID、保存字段和查询参数使用字符串，当前实现符合此项新决定。下面各次历史记录中的递增整数要求已经取消，不再作为待修改问题。

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 最初写书本 CRUD 时，需要生成 ID，并在单本查询、修改、删除时用该 ID 找到内存记录。

**模拟错误案例（根据上下文构造）：**

```python
import time

from pydantic import BaseModel

class BookPublic(BaseModel):
    id: float  # 此例沿用旧的浮点 ID，只聚焦键类型错位。
    title: str

books_dict: dict[str, BookPublic] = {}
book_id = time.time()  # 实际得到 float，不是 str。
book = BookPublic(id=book_id, title="FastAPI 入门")
books_dict[book_id] = book

# 模拟查询路由把相同 ID 当成字符串接收。
query_id = str(book_id)
print(books_dict.get(query_id))  # 预期为 None。
print(books_dict.get(book_id))   # 用原来的浮点键则能得到模型。
```

**为什么这是问题：** 创建时用浮点数作键，类型声明却说键是字符串。如果查询接口随后按字符串 ID 查找，就和创建时不是同一种键。

**模拟触发与预期现象：** 创建后，使用 `str(book_id)` 查找得到 `None`，使用原浮点数则能得到记录。这说明记录还在内存，只是查询键不同；若路由把 `None` 转为 `404`，客户端就会看到“创建成功却查不到”。这个 `404` 是对路由处理方式的推导，并非模拟中实际发送请求的结果。

路径在 HTTP 中以文本出现，不代表 Python 函数收到的参数永远是字符串；FastAPI 会按路径参数的类型声明解析。因此要一起看“创建值的类型、模型 ID 类型、路径参数类型、字典键类型”。不能只改字典注解就认为一致了。

**后续采用的方案：** 本项目设计使用服务端生成的递增整数书本 ID，相关类型统一为 `int`；同一次运行中不复用已分配 ID。这里不提供完整生成逻辑，留在书本轮次实现。

**以后回看时记住：** 错误是类型和查找方式不一致，不是“所有接口都不能使用其他类型的 ID”。

**当时状态（2026-10-14）：** 历史记录，当时尚无对应书本实现，不能标记为已修正。

</details>

<details>
<summary>2026-10-15 复发：UUID 传给 str 字段，第一本书也无法创建</summary>

**背景与位置：** 第三轮创建书本；`main.py` 的 `BookPublic`、`BookStore`、`create_book` 和 `get_book`。记录及最近核对日期均为 2026-10-15，依据为静态阅读。当前按用户分组存书，分组结构本身是合理选择。

**发现时的真实代码摘录（省略不相关字段）：**

```python
class BookPublic(BookBase):
    id: Annotated[str, Field()]

class BookStore(BookPublic):
    owner_id: Annotated[str, Field()]

books_dict: dict[str, list[BookStore]] = {}

# create_book 内：
book_id = uuid4()
book_store = BookStore(
    id=book_id,
    title=book.title,
    author=book.author,
    status=book.status,
    owner_id=current_user.id,
)
# get_book 的路径参数声明：book_id: str
```

**触发过程与预期现象：** 用户登录后，首次提交 `{"title":"Python 入门","author":"张三"}`。空书单使查重直接返回 `False`，接着执行 `BookStore(...)`。`uuid4()` 和当前 `UserPublic.id` 都是 Python `UUID` 对象，模型却要求两个字符串字段，构造时会抛出 Pydantic `ValidationError`，无法保存书本。异常发生在路由函数内部，属于服务端错误，预期为 `500`；不是请求模型拒绝输入的 `422`。此处未执行请求，也没有真实运行日志。

**根因：** Pydantic v2 的字符串字段不会替任意对象调用 `str()`；UUID 在 JSON 响应中显示为字符串，也不意味着 Python 内部已变为字符串。参见 [Pydantic 类型转换表](https://docs.pydantic.dev/latest/concepts/conversion_table/)及[案例 21](concepts.md#mistake-21)。后面的 `BookPublic(id=book_id, ...)` 也存在同类错配。

**建议改法，尚未采用：** 按本项目约定，让书本 ID 使用服务端递增正整数，公开模型和查询路径同步使用 `int`，路径加正数约束；同次运行不复用 ID。用户 ID 继续沿用已有 `UUID`，因此 `owner_id` 与当前分组字典的键可标为 `UUID`。这里外层键是用户 ID，不是书本 ID，不要为了套用旧结构把它改成书本整数。

**容易再犯：** 只把 `uuid4()` 包成 `str(...)` 虽可解决部分类型冲突，却没有满足本轮约定的整数书本 ID；只改注解也不会自动转换普通字典已经存入的键。若将来有意改用另一套 ID 方案，应整体同步生成、存储、模型和路径。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 审查口径更正：以练习计划的数据表示为准</summary>

用户明确始终按[练习计划](../../../docs/superpowers/plans/2026-10-14-memory-books-api.md)开发。计划列出的用户 ID 与 `owner_id` 使用字符串，用户字典按用户 UUID 字符串取键；书本 ID、路径参数和书本字典键使用整数，书本 ID 递增且不复用。此前建议内部用户 ID 使用 `UUID` 对象、按用户分组存书，是另一种实现选择，不能将它混入计划并要求用户同时遵守。

原现场中 UUID 值传入字符串模型的类型冲突仍是客观问题；改法应结合计划中的统一表示说明，不能要求为了匹配之前建议而改写已完成代码。仅声明路径参数为 `int` 已符合计划的整数要求；额外的正数下界校验不作为本轮必做条件。

本次仅更正审查依据，没有重新读取并确认最新业务实现，也不更新原错误的修正结论。

</details>

<details>
<summary>2026-10-15 第三轮复查：模型类型已匹配，但 UUID 与查询字符串仍不相等</summary>

**用户实际改动，静态核对日期：2026-10-15。** 以下为这次实际读取的代码摘录，省略与 ID 无关的语句：

```python
class BookPublic(BookBase):
    id: Annotated[UUID, Field()]

class BookStore(BookPublic):
    owner_id: Annotated[UUID, Field()]

books_dict: dict[UUID, list[BookStore]] = {}

# create_book：
book_id = uuid4()
book_store = BookStore(
    id=book_id,
    title=book.title,
    author=book.author,
    status=book.status,
    owner_id=current_user.id,
)
books_dict[current_user.id].append(book_store)

@app.get("/books/{book_id}", response_model=BookPublic)
async def get_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    # 已从当前用户书单取得 user_books。
    result = list(filter(lambda b: b.id == book_id, user_books))
    if not len(result):
        raise HTTPException(status_code=404, detail="图书不存在")
    return result[0]
```

**已修正的部分：** 当前用户 ID、书本 ID 的实际 UUID 值与存储模型声明相符，原先创建时“UUID 传入 str 字段”的类型冲突已经消除。分组字典的键声明也与实际存入的用户 UUID 对应。

**仍有的实际错误：** 创建响应中的 ID 经 JSON 表示为文本；客户端把它放入查询 URL 后，`book_id: str` 仍让函数收到字符串，而保存的 `b.id` 是 UUID 对象。同一个 UUID 的对象与其字符串表示不相等，所以当前用户查询自己刚创建的书也会走到 `404`。这不是归属范围错误，而是比较双方的类型错位。此结果为代码推导，没有运行请求。

**与计划的差异单独看：** 即便把查询参数改为 UUID 可以修复上述类型比较，计划第三轮仍要求递增整数书本 ID，当前 `uuid4()` 不符合该练习方案。计划的数据表还采用 `dict[int, BookStored]` 按书本 ID 存储；当前则按用户 UUID 分组存列表。后者不是导致当前 `404` 的原因，但不能把它说成与计划完全一致。用户模型沿用 UUID 对象，与计划的 UUID 字符串表示也有区别；它目前与 `owner_id` 配套，并不造成这个查询错误。

**建议改法，尚未采用：** 先按计划统一书本 ID 的生成值、模型字段、查询参数为整数，递增且同次运行不复用；结合计划的书本字典组织同步修改读取和归属检查。不要仅在比较处临时转字符串后，就把计划的整数 ID 要求标记为完成。用户 UUID 对象与字符串是另一层表示选择，不要与书本 ID 混淆。

**状态：部分修正。** 模型构造的原类型冲突已按阅读确认修正；查询比较类型及递增整数书本 ID 仍待修改。本轮只审查第三轮，不要求重做已经检查的登录流程。

</details>

<details>
<summary>2026-10-15 再次复查：统一为字符串后，查询类型问题已修正；与计划的差异仍在</summary>

**本次读取的实际代码摘录：**

```python
class UserPublic(UserBase):
    id: Annotated[str, Field()]

class BookPublic(BookBase):
    id: Annotated[str, Field()]

class BookStore(BookPublic):
    owner_id: Annotated[str, Field()]

books_dict: dict[str, list[BookStore]] = {}

# register 中生成用户标识：
user_id = str(uuid4())

# create_book 中生成书本标识：
book_id = str(uuid4())
# 随后保存 BookStore(id=book_id, ..., owner_id=current_user.id)。

@app.get("/books/{book_id}", response_model=BookPublic)
async def get_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    # 前面取得当前用户的 user_books。
    result = list(filter(lambda b: b.id == book_id, user_books))
```

**已确认修正：** 用户 ID 的生成值、模型、归属和分组键现在使用字符串；书本 ID 的生成值、保存模型与查询路径参数也都是字符串。原先 UUID 对象与字符串直接比较导致查不到的根因已消除。只能称为按代码阅读确认，未运行创建和查询。

**仍需按计划调整的内容：** 计划第三轮明确采用递增、不复用的整数书本 ID，`BookPublic.id` 与路径参数为整数；计划的书本字典按书本整数 ID 索引。当前 `str(uuid4())` 是 UUID 字符串，存储仍按用户 ID 分组，尚未采用这套练习方案。统一字符串类型解决了功能错误，并不同时完成计划中的递增整数要求。

**建议改法，尚未采用：** 以计划为准，用应用运行期间保留的计数值分配书本 ID，每次成功创建分配下一个整数，删除记录也不倒退或重用计数；书本模型、路径和相关存取一起调整。用户 ID 继续保持字符串，不要把用户和书本的标识全部改成整数。这里不提供完整实现。

**状态：** 原类型比较错误已按代码阅读确认修正；当前保留为待完成的计划差异，不将 UUID 方案本身定性为错误。此次不重新要求修改已经检查过的用户名查找和登录流程。

</details>

<details>
<summary>2026-10-15 最终选择：采用 str(uuid4())，取消递增整数要求</summary>

**用户的明确决定：** 确认 `str(uuid4())` 会生成字符串后，选择继续使用这个简单方案。它属于合理设计选择，不是需要纠正的错误；已同步更新唯一依据《内存书单后端练习计划》及辅助设计说明。

**类型转换的两个步骤：**

```python
uuid_value = uuid4()          # UUID 对象。
book_id = str(uuid_value)     # 转换后的字符串。
```

原代码的 `book_id = str(uuid4())` 就是把这两个步骤合在一起。当前 `BookPublic.id: str`、`BookStore.owner_id: str`、`get_book(..., book_id: str)` 与相应生成值一致，用户分组键也使用字符串；不需要再转为整数或添加计数器。

**计划更新范围：** 书本 ID 改为 UUID 字符串，取消递增整数要求，保留按用户 ID 字符串分组保存书本列表的结构。第四轮列表的 ID 升序按字符串排序理解，不表示创建先后。

**状态：已按代码阅读确认本条类型问题修正；原计划差异已因用户明确变更而消除。** 本次未修改业务代码、未执行模型或接口请求。历史整数方案和原错误片段保留，用于理解决策如何变化。

</details>

[返回速查](../MISTAKES.md#mistake-14)

---

<a id="mistake-15"></a>

## 15. 更新模型继承了创建模型中的必填字段

**先记住：** 继承不会自动放宽必填规则；省略字段与提交 `null` 也要区分。

*已按代码阅读确认修正 · 2026-10-15 答疑后的复查*


<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 创建书本时需要书名和作者；修改时希望只提交阅读状态，例如从 `want` 改为 `reading`，其他字段保持原值。

**模拟错误案例（根据上下文构造）：**

```python
from typing import Literal

from pydantic import BaseModel

class BookBase(BaseModel):
    title: str
    author: str
    status: Literal["want", "reading", "finished"] = "want"

class BookUpdate(BookBase):
    pass

# 模拟 PATCH 请求体交给更新模型解析的过程。
request_body = {"status": "reading"}
update = BookUpdate.model_validate(request_body)
```

**触发输入：** 向接收 `BookUpdate` 的 PATCH 接口发送：

```json
{"status": "reading"}
```

**模拟预期现象：** `model_validate()` 因缺少 `title`、`author` 抛出 Pydantic `ValidationError`。如果这个模型由 FastAPI 用来接收请求体，该类输入校验失败会对应 `422`，并在进入路由函数体之前被拒绝。示例中的 `status` 值本身合法，错误来自继承下来的两个必填字段。

**根因：** 继承模型会继承字段的必填规则。HTTP 方法写成 PATCH，并不会自动改变 Pydantic 请求模型的字段定义。

**后续实现需要分清三种输入：**

| 请求体 | 本项目约定的含义 |
| --- | --- |
| `{}` | 没有修改内容，保留原记录 |
| `{"status": "reading"}` | 只更新状态 |
| `{"title": null}` | 明确提交空值，不合法，返回 `422` |

**容易出现的下一层误解：** 在 Pydantic v2 中，`title: str | None` 没有默认值时仍是必填，只是允许值为 `None`；写成 `title: str | None = None` 才允许省略，但也会接受显式 `null`。所以后者也不能单独满足本项目“可省略、但显式空值不合法”的完整规则。见 [Pydantic v2 字段规则说明](https://docs.pydantic.dev/latest/migration/#required-optional-and-nullable-fields)。

需要表达更新输入，识别哪些字段真的提交过，并在合并前按约定处理显式空值。`model_dump(exclude_unset=True)` 可用于提取实际提交的字段；它本身不会自动拒绝 `null`。具体模型和校验留到这一轮实现。

**以后回看时记住：** “可以不传这个字段”和“传了可以是空值”是两件事，不能只看 `Optional` 这个词来判断。

**状态：** 历史记录，后续实现 PATCH 时再按完整规则确认。

</details>

<details>
<summary>2026-10-15 第四轮检查：更新模型仍要求完整字段，部分更新无法进入函数</summary>

**发现时的真实代码，main.py 的更新输入：**

```python
class BookUpdate(BookBase):
    id: Annotated[str, Field()]
```

`BookBase` 中 `title`、`author` 均无默认值，`status` 默认 `want`。因此这里必填的是 `title`、`author`、`id`，不会因使用 PATCH 或调用 `exclude_unset=True` 自动变为可省略。

**触发输入与预期现象：** 向已存在的书本路径发送 `{"status":"reading"}`，或计划允许的空对象 `{}`，都会因缺少必填字段在进入函数前返回 `422`。这些字段没有提交，不等于显式提交 `null`；当前非空字段对 `null` 的拒绝并不能解决可省略问题。未发送请求。

**建议改法，尚未采用：** 更新输入仅表示允许修改的书名、作者、状态，使这些字段可以省略，且显式空值仍按计划拒绝；资源 ID 从路径接收，不作为更新请求体的必填字段。`exclude_unset=True` 负责提取已提交字段，前提是请求已经通过输入模型校验。保留原记录的未提交值，包括状态；空对象返回原记录。

**状态：待修改（2026-10-15 静态检查）。** 原历史案例保留；本次输入模型问题是真实当前代码，不是模拟旧例。路径 ID 与请求体 ID 的另一层问题见[31](#mistake-31)。

</details>

<details>
<summary>2026-10-15 答疑：第 3 点如何改——字段可省略，接口拒绝显式 null</summary>

**当前状态：** 本次再次读取代码时，`BookUpdate(BookBase)` 仍要求 `title`、`author`、`id`。以下是建议，尚未写入业务文件或确认采用；未执行代码。

**适合当前练习的建议模型：** 更新模型直接继承 `BaseModel`，只接收可修改字段，不包含资源 ID。保留现有书名、作者约束。

```python
class BookUpdate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None = None
    author: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] | None = None
    status: Literal["want", "reading", "finished"] | None = None
```

右侧 `= None` 提供默认值，使字段可省略；`| None` 表示这个中间输入模型允许 None。它本身也会接受显式 null，所以必须配合路由中的检查，不能只修改模型就结束。

```python
update_data = book.model_dump(exclude_unset=True)
if any(value is None for value in update_data.values()):
    raise HTTPException(status_code=422, detail="更新字段不能为 null")
```

**按代码推导的区分：** 输入 `{}` 时，模型中的三个属性虽为默认 None，`exclude_unset=True` 得到的却是 `{}`；输入 `{"status":"reading"}` 只得到该状态；输入 `{"title":null}` 会保留 `{"title":None}`，由上述路由检查返回 422。`{"title":"   "}` 仍被去空白与最小长度约束拒绝。这里不要使用 `exclude_none=True`，否则显式 null 被过滤后，接口会误当成未提交。

本建议让路由拒绝显式 null，便于初学时阅读；也可以以后用字段校验器实现，不要求为本次练习增加此概念。此输入模型的 OpenAPI 会显示字段允许 null，接口还有额外的拒绝规则；如以后需要文档完整表达规则，可再调整模型声明。

参考：[Pydantic 必填与可空字段](https://docs.pydantic.dev/latest/migration/#required-optional-and-nullable-fields)、[按已提交字段序列化](https://docs.pydantic.dev/latest/concepts/serialization/#excluding-and-including-fields-based-on-their-value)。继续合并和保存见案例 16。

</details>

<details>
<summary>2026-10-15 答疑后复查：用户已实现可省略字段与 null 拒绝</summary>

**实际修正：** `BookUpdate` 直接继承 `BaseModel`，移除 id，title、author 保留 `Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]` 约束并改为 `| None = None`，status 改为 `Literal["want", "reading", "finished"] | None = None`。PATCH 中实际代码为：

```python
update_data = book.model_dump(exclude_unset=True)
if any(value is None for value in update_data.values()):
    raise HTTPException(status_code=422, detail="更新字段不能为 null")
if not update_data:
    return store_book
```

**为何有效：** `{}` 不再缺字段，提取结果为空并返回原记录；只提交状态时仅覆盖状态，不将其他默认 None 写回；显式 null 被路由拒绝；空白书名作者仍受字符串约束限制。仅改书名时不会将原状态重置为 want。

**状态：已按代码阅读确认修正。** 这是用户当前实际代码，不再只是上一轮建议；以上结果为静态分析，未执行模型或请求。

</details>

[返回速查](../MISTAKES.md#mistake-15)

---

<a id="mistake-16"></a>

## 16. 修改 `model_dump()` 的临时结果，却没有写回存储

**先记住：** `model_dump()` 的结果不是原模型；合并、校验后还要保存。

*已按代码阅读确认修正 · 2026-10-15 答疑后的复查*


<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 取出原书本后，想把 PATCH 提交的字段合并进去，让内存中的阅读状态或书名发生变化。

**先前记录的错误表达式：**

```python
book.model_dump().update(book_data)
```

**要分两种情况理解：**

1. 最初内存实际存的是普通字典。若 `book` 是字典，第一步 `.model_dump()` 就不成立，代码还没有执行合并。
2. 如果先修正存储，让 `book` 变成模型，这行仍不能实现预期的持久修改：`model_dump()` 新建一个字典，`update()` 只修改这个新字典，结果没有写回原模型或内存集合。

**模拟案例 A：原记录实际上是普通字典。**

```python
book = {"id": 1, "status": "want"}
book_data = {"status": "reading"}
book.model_dump().update(book_data)  # 预期 AttributeError：dict 没有 model_dump。
```

**模拟案例 B：改存模型之后，仍然只修改了临时字典。**

```python
from typing import Literal

from pydantic import BaseModel

class BookPublic(BaseModel):
    id: int
    status: Literal["want", "reading", "finished"]

book = BookPublic(id=1, status="want")
books_dict = {1: book}
temporary_data = book.model_dump()
temporary_data.update({"status": "reading"})

print(temporary_data["status"])  # 预期 reading。
print(book.status)               # 预期 want。
print(books_dict[1].status)      # 预期仍是 want。
```

**对应这个简化模型的修正对照：** 在案例 B 合并得到的 `temporary_data` 上，先 `new_book = BookPublic.model_validate(temporary_data)`，再 `books_dict[1] = new_book`，后续从集合读取才会得到新状态。这里仅演示校验和写回；本项目真实更新还需要下面列出的归属检查和查重步骤。

另一个相关陷阱是 `dict.update()` 原地修改字典，返回值是 `None`。写成 `new_data = temporary_data.update(...)`，不会让 `new_data` 得到合并后的字典。

**后续修正的处理顺序：**

1. 从内存取原记录，并确认归属当前用户。
2. 提取本次实际提交且合法的字段，形成候选数据。
3. 合并后校验完整记录，检查书名和作者是否与其他记录重复。
4. 全部通过后，把新记录写回内存集合。
5. 返回实际保存的结果。

示意中可使用 `candidate_data = book.model_dump()`、`candidate_data.update(changes)` 理解合并，但不能省略后面的校验和写回。先修改内存中的原对象再查重，也可能在查重失败时留下部分修改。

**以后回看时记住：** 问清楚“这次修改的是原对象还是新对象”“最后谁被保存在集合里”。不能只看调用了 `update` 就认为记录更新了。

**状态：** 历史记录，当前尚无对应更新接口可确认。

</details>

<details>
<summary>2026-10-15 第四轮检查：有了写回，但将内部模型写成了字典</summary>

**发现时的真实更新代码：**

```python
store_book = get_book(get_current_user, book_id=book.id)
store_book_model = BookUpdate(**store_book)
update_data = book.model_dump(exclude_unset=True)
update_item = store_book_model.model_copy(update=update_data)
books_dict[current_user.id][book.id] = jsonable_encoder(update_item)
return update_item
```

当前内存声明为 `dict[str, dict[str, BookStore]]`，创建接口保存 `BookStore`，查重按 `b.title`、`b.author` 读取属性。

**触发前提：** 当前实际更新会先被[31](#mistake-31)的协程/参数调用错误阻断。修好这些错误、但保留这里转换并写回的方式后，才会暴露本条后续问题，不能声称它现在已经成功写入过错误记录。

**根因与推导现象：** `jsonable_encoder(update_item)` 得到 JSON 兼容的字典，写回后这一项不再是 `BookStore`。之后创建时遍历这条记录，`b.title` 会因实际对象为 dict 而失败。另一方面，候选模型使用 `BookUpdate`，本身不包含内部 `owner_id`，从原完整记录转换到这个输入模型还会丢弃该字段。

**这次与旧问题的区别：** 旧例是没有保存合并结果；这次已经写回字典，但写回的数据表示和内部字段不完整。类型注解不会自动把赋值转换回模型。

**建议改法，尚未采用：** 基于原 `BookStore` 的完整数据合并更新输入，保留服务端的 `id`、`owner_id`，校验最终完整记录并查重，通过后将 `BookStore` 实例写回。不要为了返回 JSON，提前把内存里的模型也转成字典。

**校验提醒：** `model_copy(update=...)` 复制并覆盖字段，不会重新校验 `update` 数据；本次阅读本地 Pydantic `main.py` 中该方法的说明确认了这一点。按计划应先合并为完整数据，再用 `BookStore.model_validate(...)` 等方式校验，成功后才写回。不能把复制成功当作最终模型已经校验通过。

**为何教程示例可以这样写：** FastAPI [部分更新教程](https://fastapi.tiangolo.com/tutorial/body-updates/)示例的存储本来就使用普通字典，而本练习选择存 Pydantic 模型；需要结合自己的存储表示理解示例。[jsonable_encoder](https://fastapi.tiangolo.com/tutorial/encoder/) 用于生成 JSON 兼容数据，不会保持原模型类型。

**状态：待修改（2026-10-15 静态检查，后续错误有前置条件）。** 未执行更新或其他请求。

</details>

<details>
<summary>2026-10-15 答疑：第 4 点如何改——从完整存储模型合并，再保存模型</summary>

**本次读到的真实改动：** 用户已用 `user_books.get(book_id)` 取得原记录，但仍手工构造 `BookUpdate(title=store_book.title, author=store_book.author, status=store_book.status, id=store_book.id)`，再 `model_copy`，最后 `jsonable_encoder` 写回。前者丢掉内部 `owner_id`，后者把值改为字典，原问题仍待修改。此为本次代码摘录，不表示执行过更新。

**建议替换的核心流程，尚未采用：** 前提是已按路径 ID 找到当前用户的 `store_book: BookStore`，且按案例 15 提取并检查了 `update_data`。

```python
candidate_data = store_book.model_dump()
candidate_data.update(update_data)
update_item = BookStore.model_validate(candidate_data)

for other in user_books.values():
    if (
        other.id != book_id
        and other.title == update_item.title
        and other.author == update_item.author
    ):
        raise HTTPException(status_code=409, detail="这本书已在书单中")

user_books[book_id] = update_item
return update_item
```

**每一步的数据类型与作用：** `store_book` 是原完整模型；`model_dump()` 创建包含 id、owner_id 的新字典，修改这个字典不会提前改动原记录。`update_data` 只含提交过的可修改字段。合并后通过 `BookStore.model_validate` 重新得到完整存储模型；查重排除当前书本，全部通过后才替换内存值。公开响应继续由 `response_model=BookPublic` 过滤，不需要转换存储数据。

**最新现场中的两个相邻问题：** 取书后应检查 `if store_book is None`，目前的 `if not book` 检查的是已校验的请求体，不能判断目标书本是否存在；不存在时后面的 `store_book.title` 会失败。当前提前调用 `exist_book(user_books.values(), book)` 又会把原记录算进去，原值更新可能误报重复；改为合并后按上例查重，另见 25、31。

**建议的完整顺序：** 取原记录 → 不存在返回 404 → 提取提交字段 → 显式 null 返回 422 → 空更新返回原记录 → 合并为完整数据 → 校验 BookStore → 排除自身查重 → 写回模型。任一步校验或查重失败都不替换内存记录。

参考：[模型校验与复制](https://docs.pydantic.dev/latest/concepts/models/)。这是答疑建议，15、16 仍为待修改，后续读取用户实际改法再更新。

</details>

<details>
<summary>2026-10-15 答疑后复查：用户已从完整记录合并、校验并写回模型</summary>

**实际修正代码：**

```python
candidate_data = store_book.model_dump()
candidate_data.update(update_data)
update_item = BookStore.model_validate(candidate_data)
# 在此遍历其他书本查重，冲突时抛出 409，详见 25。
user_books[book_id] = update_item
return update_item
```

**为何有效：** 合并的新字典来自完整的 BookStore，因此保留原 id 与 owner_id；使用 `model_validate` 校验后得到的仍是 BookStore。保存前没有修改原模型，查重抛出异常时不会写入候选值；保存不再调用 jsonable_encoder，后续创建与排序仍可按模型属性访问。

**状态：已按代码阅读确认修正。** 保留旧的未写回、错误模型转换与字典写回现场；没有执行接口，不将此结论描述为测试通过。

</details>

[返回速查](../MISTAKES.md#mistake-16)

---

<a id="mistake-17"></a>

## 17. 将 `filter()` 的结果当作列表：切片或求长度

**先记住：** `filter` 返回迭代器，不能直接切片或 `len()`；只判断是否存在时可用 `any()`。

*已按代码阅读确认第三轮修正 · 2026-10-15*


<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 最初尝试给书单加搜索和分页，先筛选匹配标题的记录，再取其中一段返回。

**模拟错误案例（根据上下文构造）：**

```python
from pydantic import BaseModel

class BookPublic(BaseModel):
    title: str  # 仅保留搜索涉及的字段。

books_dict = {
    1: BookPublic(title="FastAPI 入门"),
    2: BookPublic(title="Python 入门"),
}
keyword = "FastAPI"
book_list = filter(
    lambda book: keyword in book.title,
    books_dict.values(),
)
page = book_list[0:10]  # 预期 TypeError：filter 对象不能这样切片。
```

**模拟条件：** 此例故意让记录都是真正的模型，保证 `book.title` 没问题，只暴露筛选结果不能切片的错误。原实现中混存字典造成的另一层问题，在下面单独解释。

**根因一：结果不是列表。** Python 3 的 `filter()` 返回按需取值的迭代器，不能像列表那样用 `[start:end]` 切片。上面的切片操作会遇到 `filter` 对象不支持下标访问的问题。

**根因二：筛选条件里的记录类型也可能不对。** 旧实现实际保存字典时，`book.title` 同样不成立，应该按字典取键；如果统一保存模型，才使用属性读取。`filter()` 还具有惰性，筛选函数中的错误可能要到真正迭代结果时才暴露，不能因创建 `filter` 没报错就认为条件正确。

**正确思路示意，前提是统一保存模型：**

```python
# 沿用本条模拟案例中的 books_dict 和 keyword。
skip = 0
limit = 10
matched_books = [
    book for book in books_dict.values()
    if keyword in book.title
]
page = matched_books[skip:skip + limit]
```

也可以先 `list(filter(...))` 再切片。重点是先确认每条记录的类型，再确认集合操作返回的类型。

**以后回看时记住：** 一个变量叫 `book_list` 不代表它就是 `list`，正如 `user_store_info` 不代表它是模型。

**状态：** 历史记录。当前第一版暂不实现搜索和分页，这段不是现在要加入项目的功能。

</details>

<details>
<summary>2026-10-15 复发：有记录后，len(filter(...)) 中断查重</summary>

**背景与位置：** 第三轮；`main.py` 的 `exist_book`。记录及最近核对日期为 2026-10-15，仅静态阅读。

**发现时的真实代码：**

```python
async def exist_book(user_books: list[BookStore], book: BookCreate):
    """判断是否书本是否重复，标题与作者唯一"""
    if not len(user_books):
        return False
    return len(
        filter(
            lambda b: b.title.find(book.title) > -1 and b.author.find(book.author) > -1,
            user_books,
        )
    )
```

**触发条件：** 先解决[案例 14](#mistake-14)的模型构造问题，成功存入一本书，再创建第二本。只要 `user_books` 非空，就会执行 `len(filter(...))`；无论第二本是否重复，都无法正常完成查重。

**预期现象：** `TypeError: object of type 'filter' has no len()`，未捕获时请求成为服务端错误。空列表分支提前返回，所以第一次创建不会暴露此问题。这是静态推导，没有运行结果。

**根因：** `filter()` 生成迭代器，而不是有长度的列表。`len()` 也不会自动遍历它来计数；筛选条件本身还有[案例 25](#mistake-25)的独立错误。

**建议改法，尚未采用：** 这里只需要“是否存在”，可用 `any(...)`；只要一条匹配便返回 `True`，不用先统计数量。结合精确比较，局部提示为：

```python
any(b.title == book.title and b.author == book.author for b in user_books)
```

若确实需要列表或长度，可以先转换成列表，但本处没有必要。给函数写成 `async def` 不会改变 `filter()` 的返回类型。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 第三轮复查：先转 list 再 len，已修正</summary>

**实际修正代码，exist_book：**

```python
if not len(user_books):
    return False
return len(
    list(
        filter(
            lambda b: (b.title == book.title) and (b.author == book.author),
            user_books,
        )
    )
)
```

**修正说明：** `list()` 先把迭代结果收集成列表，之后 `len()` 合法。调用方通过 `if result:` 判断数量是否非零，能够用于查重；空列表分支返回 `False` 也不会阻断当前逻辑。不强制改成 `any()`，它只是可选简化。

**状态：已按代码阅读确认本轮求长度问题修正（2026-10-15）。** 没有运行接口或测试；旧分页切片问题继续作为历史案例保留。

</details>

[返回速查](../MISTAKES.md#mistake-17)

---

<a id="mistake-18"></a>

## 18. 分页参数含义和约束写法不一致

**先记住：** 跳过条数用 `[skip:skip + limit]`；数值上界用 `le`。

*旧版历史问题 · 暂不判断新实现*

<details>
<summary>展开案例：背景、代码、原因与修正</summary>

**发生背景：** 给列表接口设计 `skip` 和 `limit`，希望客户端能控制跳过多少条、最多返回多少条。

**模拟案例 A：把跳过条数当成了页索引。**

```python
records = list(range(1, 31))  # 用 1～30 代表已经排好序的记录 ID。
skip = 2
limit = 10
start = skip * limit
print(records[start:start + limit])  # 预期得到 ID 21～30。

# 按“跳过两条”的含义修正：
print(records[skip:skip + limit])    # 预期得到 ID 3～12。
```

**模拟案例 B：把 `max` 当成数值上限参数。**

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/books")
def list_books(limit: Annotated[int, Query(max=50)] = 10):
    return {"limit": limit}
```

对这个简化路由，考虑输入 `GET /books?limit=100`：不能因为写了 `max=50` 就推定已有 `limit <= 50` 校验。它没有使用正式的数值上界约束 `le`；正确声明见下方。此处不记录实际请求结果，不要求运行该路由。

**参数含义为什么错位：** 如果客户端传 `skip=2, limit=10`，并把 `skip` 理解为“跳过两条”，应从索引 2 开始；`skip * limit` 却从索引 20 开始，已经把 `skip` 当成从 0 开始的页索引。

| 对外定义 | 起点计算 | 示例 |
| --- | --- | --- |
| `skip` 是跳过的条数 | `skip` | `skip=2, limit=10` 取 `[2:12]` |
| `page` 是从 1 开始的页码 | `(page - 1) * limit` | `page=2, limit=10` 取 `[10:20]` |

两种设计都能用，但参数名、文档和计算方式必须一致。

**约束写法的另一个问题：** 数字上下界使用 `ge`、`le` 等参数，不能把 `max` 当作声明数值上限的写法。`Query(max=50)` 不应被认为已经可靠地实现了 `limit <= 50` 的校验。

**以后扩展时的声明示意：**

```python
skip: Annotated[int, Query(ge=0)] = 0
limit: Annotated[int, Query(ge=1, le=50)] = 10
```

**以后回看时记住：** 先用具体数字手算一次参数的业务含义，再写切片公式；数值约束和字符串长度约束也不是同一组参数。

**状态：** 历史记录，搜索与分页推迟到后续扩展。

</details>

[返回速查](../MISTAKES.md#mistake-18)

---

<a id="mistake-25"></a>

## 25. 把包含关系当作书名和作者的重复规则

**先记住：** 本项目查重比较处理后的完整书名和作者，两项都相等才重复。

*创建与更新查重均已按代码阅读确认修正 · 2026-10-15*



<details>
<summary>展开案例：短书名被误判为重复，创建顺序还会影响结果</summary>

**背景与位置：** `main.py` 的 `exist_book`，目标是同一用户不能重复添加相同书名、相同作者的书。当前已经只检查该用户的列表，这个范围是正确的。

**发现时的真实条件：**

```python
lambda b: b.title.find(book.title) > -1 and b.author.find(book.author) > -1
```

**具体触发示例：** 已存书名 `Python 入门`、作者 `张三`，随后提交 `{"title":"Python","author":"张三"}`。两个书名不同，按约定应允许创建；但已有标题包含新标题，作者又相同，两项 `find()` 都返回非负数。反过来先存 `Python`，再提交 `Python 入门`，这个条件又不匹配。

**预期现象与前提：** 当前会先被[案例 17](#mistake-17)的 `len(filter(...))` 阻断；修好它但保留上述条件后，才会出现误判重复、返回 `409` 的问题。未实际发送请求。

**根因：** `str.find()` 判断子字符串是否出现，不表示两个字符串相等；包含关系还有方向，不能用于本项目的唯一性判断。作者同样需要精确比较。

**建议改法，尚未采用：** 使用 `b.title == book.title and b.author == book.author`，继续限定当前用户；请求模型已负责去两端空白，查重和保存使用同一份处理后数据。不同用户拥有同名同作者的书应被允许，状态不参与查重。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 第三轮复查：完整比较 title 和 author，已修正</summary>

**实际修正，exist_book 的筛选条件：**

```python
lambda b: (b.title == book.title) and (b.author == book.author)
```

**修正说明：** 两个字段都相等才计为重复，不再将短书名误判为已有长书名；仍然只遍历当前用户的列表，状态不参与判断。当前处理后数据同时用于查重和保存。

**状态：已按代码阅读确认修正（2026-10-15）。** 未执行请求。

</details>

<details>
<summary>2026-10-15 第四轮检查：创建查重保留正确，修改缺少查重</summary>

**本次实际代码事实：** `create_book` 先 `await exist_book(user_books.values(), book)` 再保存；`update_book` 在 `update_data = book.model_dump(exclude_unset=True)` 后直接复制、写回，没有重复检查，也没有在判重时排除当前书本的逻辑。完整更新现场见[31](#mistake-31)。

**具体场景：** 当前用户已有书 A（`Python 入门`、`张三`）与书 B（`FastAPI 入门`、`李四`）。将书 B 修改为与 A 相同的完整书名和作者，按计划应返回 `409`，并保留 B 原来的数据。

**触发前提与推导：** 需要先修复当前 PATCH 的模型和调用错误。若修好这些问题但不补查重，上述修改会直接写回，生成同一用户下的重复组合。当前没有运行请求，不能说已实际产生重复。

**建议改法，尚未采用：** 先合并得到完整候选记录，在当前用户的书单中查重，排除 `id == 当前路径 book_id` 的那本；其余书只要标题、作者都相同，就在写入前返回 `409`。只提交原来的书名、作者或仅修改状态不应与自己冲突。

**状态：创建查重已按代码阅读确认；第四轮更新查重待修改（2026-10-15）。** 保留此前创建查重的修正记录，不把它改写为创建仍有问题。

</details>

<details>
<summary>2026-10-15 答疑时复看：已加查重，但检查的是请求体且未排除自身</summary>

**当前真实片段：** `result = await exist_book(user_books.values(), book)`，结果非零就返回 409，位置在合并旧记录之前。原来的“没有调用查重”已有改动，但完整规则尚未满足。

**触发与推导：** 给 A 提交与其现有值相同的书名、作者，当前 helper 会把 A 本身算成重复，误报 409。改成部分更新模型后，若只修改书名，请求体 author 为默认 None；应当与原作者合并后判重，不能只用未完整的输入模型判断。未执行请求。

**建议与状态：** 合并并校验最终 BookStore，遍历当前用户记录时排除相同 ID，见案例 16 的示例。待修改；保留此前创建查重已修正的结论。

</details>

<details>
<summary>2026-10-15 答疑后复查：已检查合并结果，并排除当前记录</summary>

**用户实际修正代码：**

```python
for other in user_books.values():
    if (
        other.id != book_id
        and other.title == update_item.title
        and other.author == update_item.author
    ):
        raise HTTPException(status_code=409, detail="这本书已在书单中")
```

**为何有效：** 位于 BookStore 合并校验之后、内存写入之前；只比较当前用户的其他书本与最终书名作者组合，不再比较不完整的请求体，也不会把原记录自身当作冲突。只改状态或提交原书名作者时不会因自己重复而误报；与其他书重复时写回尚未发生。

**状态：创建与更新查重均已按代码阅读确认修正。** 未运行请求。

</details>

[返回速查](../MISTAKES.md#mistake-25)

---

<a id="mistake-26"></a>

## 26. 单本查询直接返回存储模型，带出 owner_id

**先记住：** 定义了公开模型，不代表其他接口会自动按它过滤响应。

*已按代码阅读确认响应模型配置修正 · 2026-10-15*


<details>
<summary>展开案例：创建时返回公开模型，查询时却返回完整存储对象</summary>

**背景与位置：** `main.py` 的 `BookStore`、`GET /books/{book_id}`。存储模型比 `BookPublic` 多出内部归属字段；设计约定公开书本只返回 `id`、`title`、`author`、`status`。

**发现时的真实代码摘录：**

```python
class BookStore(BookPublic):
    owner_id: Annotated[str, Field()]

@app.get("/books/{book_id}")
async def get_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    # 前面已从当前用户书单查询，并处理不存在的情况。
    return result[0]
```

**触发条件与预期现象：** 解决创建阻断问题后，查询自己已创建的书。`result[0]` 是保存的 `BookStore`；此路由没有响应模型或返回类型来限制输出，预期 JSON 包含 `owner_id`。这不表示能读取其他用户的书，当前按用户查询的范围限制仍有效；问题是返回字段超出约定。未运行接口。

**根因：** 创建接口手工构造的 `BookPublic` 只影响那一次返回；模型继承和类名不能替另一个路由声明输出规则。

**建议改法，尚未采用：** 查询路由声明 `response_model=BookPublic`，让 FastAPI 按公开模型校验、过滤输出；或显式构造公开模型后返回。可以继续保存包含归属的完整对象。见 [FastAPI 响应模型](https://fastapi.tiangolo.com/tutorial/response-model/)。已有列表接口也直接返回存储对象，第四轮实现列表时需要应用同一原则。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 第三轮复查：声明公开响应模型，已修正</summary>

**实际修改的路由声明：**

```python
@app.get("/books", response_model=list[BookPublic])
@app.post("/books", response_model=BookPublic, status_code=201)
@app.get("/books/{book_id}", response_model=BookPublic)
```

这三行分别摘自三个函数的装饰器，并非连续堆在同一个函数上。查询函数仍返回 `BookStore`，但现在明确按 `BookPublic` 限制输出，公开模型没有 `owner_id`。列表同样增加了公开模型数组的声明。

**状态：已按代码阅读确认响应模型配置修正（2026-10-15）。** 查询路径仍有案例 14 的类型问题，不能据此称整个查询接口已通过运行验证。

</details>

[返回速查](../MISTAKES.md#mistake-26)

---

<a id="mistake-27"></a>

## 27. 额外输入：忽略或拒绝的设计选择

**先记住：** 计划不强制额外字段返回 `422`；服务端不采用客户端的 ID 或归属即可。

*已解释 · 强制修改要求已撤回 · 2026-10-15*

**最新更正：** 用户明确以练习计划为唯一依据。计划没有规定所有额外字段必须返回 `422`，`extra="forbid"` 不作为第三轮完成条件。此前把辅助设计文档中的具体选择作为必改问题，是助手审查口径不一致，不是用户犯错。本条保留为概念说明；以下“待修改”等措辞仅属于当时的历史记录，由此更正取代。

<details>
<summary>展开案例：多余字段被静默丢弃，没有按约定返回 422</summary>

**背景与位置：** `main.py` 的 `BookCreate`。创建输入只允许 `title`、`author`、`status`，客户端提交任何额外字段都应返回 `422`。

**发现时的真实代码：**

```python
class BookCreate(BookBase):
    pass
```

`BookBase` 也没有设置 `model_config`。模拟提交的输入是：

```json
{"title":"Python","author":"张三","id":999,"owner_id":"someone"}
```

**预期现象与前提：** Pydantic 默认忽略额外字段，所以该输入不会因为多出的 `id`、`owner_id` 被请求模型拒绝；当前路由随后还会遇到案例 14 的错误。解决创建阻断后，它会像普通创建一样继续处理，而不是按本项目约定返回 `422`。没有实际运行。这里不是说客户端能够覆盖归属：当前服务端仍使用 `current_user.id` 设置归属。

**根因：** “模型中没这个字段”和“禁止传这个字段”不同。默认策略是丢弃额外输入，并非拒绝输入。见 [Pydantic extra 配置](https://docs.pydantic.dev/latest/api/config/#pydantic.config.ConfigDict.extra)。

**建议改法，尚未采用：** 引入 `ConfigDict`，在创建输入模型内加 `model_config = ConfigDict(extra="forbid")`。配置放在需要拒绝额外输入的模型上即可；不用为这条规则重写所有模型。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 补充答疑：没声明的字段，为什么不会自动拒绝？</summary>

**提问背景：** 用户不理解第三轮审查第五点。这里补充输入处理过程，不修改业务实现。当天再次阅读时 `BookCreate(BookBase)` 仍为 `pass`，本条继续待修改；不据此重新判断其他问题的修正状态。

**先区分两个地方：** 客户端可以在原始 JSON 里写任何键；`BookCreate` 决定这些键如何被处理，不会限制客户端能发送哪些字节。它继承的字段是 `title`、`author`、`status`，所以 `id`、`owner_id`、拼错的 `statsu` 都属于额外字段。

沿用上面的请求，输入同时包含 `title`、`author`、`id`、`owner_id`。只讨论本条的字段解析，假定其他字段合法：

| 配置 | 对额外字段的处理 | 是否因额外字段报错 |
| --- | --- | --- |
| `ignore`，默认 | 丢弃 `id`、`owner_id`，生成仅含声明字段的模型 | 否 |
| `forbid` | 拒绝这份输入，不能正常生成模型 | 是 |
| `allow` | 接受额外字段，并把它们保存在模型的额外数据中 | 否 |

**默认情况下进入函数的值，概念示意：**

```python
# FastAPI 已把请求体解析成 BookCreate，原始输入中的额外字段被忽略。
book.title   # "Python"
book.author  # "张三"
book.status  # "want"，因为没有提交 status，采用默认值。
# book 中没有从该输入保留下来的 id、owner_id 字段。
```

这不表示整次请求一定成功：其他创建逻辑仍可能报错；只表示额外字段本身没有造成输入校验失败。

**建议写法，非用户实际修正：**

```python
from pydantic import ConfigDict

class BookCreate(BookBase):
    model_config = ConfigDict(extra="forbid")
```

`model_config` 是模型的配置，不是让客户端提交的新业务字段；继承的 `title`、`author`、`status` 保持有效。配置之后，上面的额外输入在请求模型校验阶段产生 `extra_forbidden` 错误，由 FastAPI 返回 `422`，`create_book` 的函数体不执行。若直接在 Python 中调用这个模型，得到的是 Pydantic `ValidationError`，不会凭空产生 HTTP 响应。

**为什么本项目选 forbid：** 接口约定明确只接收三个业务字段。即使服务端随后自行生成 ID、从登录用户取得归属，忽略多余输入也不等于告知客户端“这种请求不被接受”。拼写错误也会更清楚：提交 `"statsu":"reading"` 时，默认忽略会让真正的 `status` 采用 `want`；禁止额外字段则能提示客户端改正拼写。

`ignore` 和 `allow` 是其他场景中的合理选择，不是 Pydantic 的错误；本条问题是当前默认行为没有满足本项目的请求约定。创建请求不接受 ID，不影响服务端存储模型保存 ID，也不影响公开响应返回 ID，各模型承担不同职责。

**资料：** [Pydantic 额外输入说明](https://docs.pydantic.dev/latest/concepts/models/#extra-data)。上述代码、输入和结果用于解释，未执行测试或请求。

</details>

<details>
<summary>2026-10-15 补充答疑：正常前端不传这些字段，还需要禁止吗？</summary>

**用户的理解是成立的：** 按约定编写的创建页面只提交书名、作者、状态，通常不会附带 `id` 或 `owner_id`。对于这样的正常请求，忽略或禁止额外字段不会造成处理差异。

**两处规则的职责：** 前端代码决定页面通常发什么；后端输入规则决定收到不符合预期的请求时怎么办。Postman、脚本可以直接调用接口，浏览器的开发者工具也可以发送不同的请求；请求不必来自既定页面。但本条无需以这些情况为由要求引入复杂防护。

**本项目的关键前提：** 服务端自行生成书本 ID，并从当前登录用户取得 `owner_id`，不使用客户端同名输入。此前指出的问题不是“默认忽略会让用户篡改归属”，而是“默认忽略没有落实文档中额外字段返回 422 的约定”。

**设计选择与错误的区别：** `extra="forbid"` 不是 FastAPI 的强制要求。约定“多传字段就忽略”也可以是合理设计；如果采用它，应同步调整接口文档，第 27 条保留为概念学习记录，不再作为待修缺陷。本轮用户正在讨论理由，尚未明确更改约定，因此不擅自调整设计或业务代码。

**后续审查表述：** 本条应称为“与当前接口约定不一致”，不能将 `ignore` 本身定性为程序错误或安全漏洞。此补充是概念澄清，没有执行代码或请求。

</details>

<details>
<summary>2026-10-15 第三轮复查：用户选择 forbid，普通字典配置有效</summary>

**实际读取的代码：**

```python
class BookCreate(BookBase):
    model_config = {"extra": "forbid"}
```

用户当前选择明确拒绝额外字段。Pydantic v2 的 `model_config` 可以使用这样的字典配置，不要求必须写成 `ConfigDict(...)`。该选择不影响继承的书名、作者和状态字段，也不改变“计划不把 forbid 作为必做项”的更正。

**状态：已按代码阅读确认配置存在（2026-10-15）；设计选择已解释，不作为用户历史错误。** 未运行校验或请求。

</details>

[返回速查](../MISTAKES.md#mistake-27)

---

<a id="mistake-28"></a>

## 28. 作者长度限制的设计取舍

**先记住：** 计划要求书名、作者非空；具体长度上限属于可选设计。

*可选建议 · 原强制修改要求已撤回 · 2026-10-15*

**最新更正：** 计划没有规定作者必须允许多长、必须删除书名上限或必须去两端空白。因此“作者可能超过五个字符”保留为设计建议，不作为完成第三轮的必改项。计划明确要求的非空校验仍要保留。下面保留原检查代码和解释，其中“约定为去空白后非空、所有上限都需移除、待修改”的结论由此更正取代；本次未重新检查代码。

<details>
<summary>展开案例：作者不只有两个到五个字符</summary>

**背景与位置：** `main.py` 的 `BookBase`，被创建模型继承。约定没有作者至少两字、最多五字或书名最多五十字的规则。

**发现时的真实代码：**

```python
title: Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
author: Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=5)
]
```

**触发输入示例：** `{"title":"百年孤独","author":"加西亚·马尔克斯"}`，作者超过五个字符；或 `{"title":"诗集","author":"佚"}`，作者只有一个字符。二者去掉两端空白后都非空，却会在进入路由之前因作者长度返回 `422`。书名超过五十个字符也会遇到额外上限。均为静态推导，未发送请求。

**根因：** Pydantic 正确执行了写下的约束，问题在于这些约束比既定业务要求更严格。不能只看校验代码能工作，还要确认哪些输入应该被接受。

**建议改法，尚未采用：** 当前书名和作者都保留 `strip_whitespace=True, min_length=1`；如果以后决定增加上限，先把限制写进接口约定，再同步模型。用户名的长度规则属于另一个字段，不应直接套用。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 第三轮复查：已移除额外长度上下限，但非空校验也一并移除了</summary>

书名、作者当前均仅保留 `StringConstraints(strip_whitespace=True)`；原作者 2～5 字限制和书名 50 字上限已移除。上限移除本身不是计划完成条件，不因此声称修复了一个必改缺陷。

需要单独保留的要求是非空：当前没有 `min_length=1`，空字符串会通过校验。错误现场、具体输入和建议已追加到同类[案例 04](registration-login.md#mistake-04)，不在此重复创建错误编号。

**状态：可选建议的变更已阅读；非空问题待修改，见案例 04（2026-10-15）。**

</details>

<details>
<summary>2026-10-15 再次复查：非空约束已补回</summary>

最新 `BookBase` 的书名和作者均已设置 `StringConstraints(strip_whitespace=True, min_length=1)`。前一次复查发现的非空问题已按阅读确认修正，实际代码见[案例 04](registration-login.md#mistake-04)；这里继续保留为长度设计的可选建议，不增加上限要求。未运行请求或测试。

</details>

[返回速查](../MISTAKES.md#mistake-28)

---

<a id="mistake-29"></a>

## 29. 创建路由没有指定成功状态码，默认仍是 200

**先记住：** HTTP 方法写成 POST，不会自动把成功状态码改为 `201`。

*已按代码阅读确认修正 · 2026-10-15*


<details>
<summary>展开案例：返回了新资源，仍需显式声明 201</summary>

**背景与位置：** `main.py` 的 `POST /books`。本项目约定创建成功以 `201` 返回公开书本。

**发现时的真实代码摘录：**

```python
@app.post("/books")
async def create_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book: BookCreate
):
    # 创建与保存过程省略。
    return BookPublic(
        id=book_id, title=book.title, author=book.author, status=book.status
    )
```

**触发条件与预期现象：** 解决模型构造与查重阻断后，创建一本不重复的书。如果保留这份路由声明，成功响应会使用默认 `200`，而不是约定的 `201`。当前还没有成功运行该路径，此处仅推导状态码配置的行为。

**根因：** 返回模型决定数据内容，路由的 `status_code` 才声明默认响应状态。FastAPI 不会根据函数名、POST 方法或是否新增记录自动判断。见 [FastAPI 响应状态码](https://fastapi.tiangolo.com/tutorial/response-status-code/)。

**建议改法，尚未采用：** 在创建路由装饰器上设置 `status_code=201`，也可使用对应的 `status.HTTP_201_CREATED` 常量；已有 `409` 异常仍按异常自身的状态码返回。

**实际修正：** 待用户修改后追加。**状态：待修改。**

</details>

<details>
<summary>2026-10-15 第三轮复查：显式配置 status_code=201，已修正</summary>

**实际修正代码：**

```python
@app.post("/books", response_model=BookPublic, status_code=201)
```

现在创建路由明确声明成功状态码 `201`，不再使用默认 `200`。这是路由配置的静态核对，未执行请求，不代表其他规则已全部满足。

**状态：已按代码阅读确认修正（2026-10-15）。**

</details>

[返回速查](../MISTAKES.md#mistake-29)

---

<a id="mistake-30"></a>

## 30. 书本如何用字典组织：按 ID 定位与按书名作者查重

**先记住：** 可以使用 `user_id → book_id → BookStore`；ID 用于稳定定位，书名与作者用于判断重复。

*已采用嵌套字典 · 原初始化、取值问题已修正 · 2026-10-15*


<details>
<summary>展开说明：两种字典方案、增删改查及当前转换中遗漏的位置</summary>

**背景：** 用户觉得按用户名取用户的字典操作清楚，而按用户保存书本列表后，查询、修改和删除都要找元素。此次讨论数据结构，没有要求助手实现第四轮，也不把原列表设计判为错误。

**当前实际读取的结构与索引方式：**

```python
books_dict: dict[str, dict[str, BookStore]] = {}

async def exist_book(user_id: str, book: BookCreate):
    """判断是否书本是否重复，标题与作者唯一"""
    return (books_dict.get(user_id, {})).get(f"{book.title} - {book.author}", False)

def get_books_with_user_id(user_id: str):
    return list((books_dict.get(user_id, {})).values())

# create_book 内：
user_books = get_books_with_user_id(current_user.id)
if not len(user_books):
    user_books = books_dict[current_user.id] = []
result = await exist_book(current_user.id, book)
# 构造 book_store 后：
books_dict[current_user.id][f"{book.title} - {book.author}"] = book_store

# get_book 内：
user_books = books_dict.get(current_user.id)
# 中间包含空书单的 404 判断。
result = list(filter(lambda b: b.id == book_id, user_books))
```

**两种合理方案：**

| 方案 | 结构 | 需要理解的地方 |
| --- | --- | --- |
| 单层字典 | `dict[str, BookStore]`，键为书本 ID | 按 ID 取得后，检查 `owner_id`；列表和查重要筛选当前用户 |
| 按用户分组的嵌套字典 | `dict[str, dict[str, BookStore]]`，外键用户 ID，内键书本 ID | 先获取当前用户书单，再按书本 ID 操作；查重遍历该用户的值 |

**本次建议，非用户已选定：** 沿用现有按用户分组的思路，把内层键设为 `book_id`，可以减少改动。示意关系为 `books_dict[user_id][book_id] = book_store`，每个 ID 的实际生成方式仍是用户已确定的 `str(uuid4())`。计划暂不改动，避免把一个建议提前当成新要求。

**局部操作示意，不是完整路由实现：**

```python
# 创建时，为新用户建立空字典；已有书单则复用。
user_books = books_dict.setdefault(current_user.id, {})
user_books[book_store.id] = book_store

# 查询时不创建书单；查不到时由接口返回约定的 404。
user_books = books_dict.get(current_user.id, {})
book = user_books.get(book_id)

# 以下修改、删除均以已经找到当前用户的目标记录为前提。
# updated_book 表示已完成合并、校验和查重的 BookStore。
user_books[book_id] = updated_book
user_books.pop(book_id)

# 返回该用户的全部记录：
records = list(user_books.values())
```

`get(user_id, {})` 在用户不存在时得到的是临时默认字典，不会自动写入外层，所以创建阶段要明确保存新字典，或使用 `setdefault`。以 `book_id` 作键后，修改书名不需要移动字典键；查重检查该用户 `.values()` 中的 `title`、`author`，修改时排除当前书本。

**为何不推荐当前书名作者拼接键：** 字段可能被修改，键也得跟着更新；接口路径只给书本 ID，仍不能直接按这个键查书。分隔符还可能出现在内容中，例如标题 `A - B`、作者 `C` 与标题 `A`、作者 `B - C` 都拼成 `A - B - C`，会产生错误的唯一性判断。若以后确实需要组合键，可用元组表达组合，但它仍不替代按书本 ID 定位；当前练习不需要维护第二套索引。

**结构转换中已看到的两处实际遗漏，尚未运行：**

1. 第一次创建时仍将 `books_dict[current_user.id]` 设为 `[]`。随后 `exist_book` 对它调用 `.get(...)`，会先遇到列表没有 `get` 的 `AttributeError`；即便绕开查重，列表也不能用书名字符串作下标写入。内层既然选字典，初始化也应为 `{}`。类型注解不会替代码转换容器。
2. `get_book` 直接迭代内层字典，拿到的是字符串键，而不是 `BookStore`，所以筛选条件的 `b.id` 不成立。若只遍历记录，应使用 `.values()`；若内层键改为书本 ID，可直接 `.get(book_id)`，不用筛选。

**当前状态：** 数据结构方案为建议，未改计划或业务实现；两处转换遗漏已保存现场，待用户自行调整后再核对。PATCH 仍在编写中，本次未做完整第四轮审查。没有执行代码、接口或测试。

</details>

<details>
<summary>2026-10-15 第三、四轮检查：用户已采用按用户、书本 ID 分层的字典</summary>

**实际修正摘录：**

```python
books_dict: dict[str, dict[str, BookStore]] = {}

# create_book：
user_books = books_dict.setdefault(current_user.id, {})
result = await exist_book(user_books.values(), book)
# 完成查重并构造 book_store 后：
books_dict[current_user.id][book_id] = book_store

# get_book：
user_books = books_dict.get(current_user.id, {})
book = user_books.get(book_id)
if not book:
    raise HTTPException(status_code=404, detail="图书不存在")
return book
```

**已修正的部分：** 内层初始化为字典，不再混入列表；保存键是稳定的书本 ID；查询直接按该 ID 取模型，查重明确遍历 `.values()`。上次因列表 `.get` 或遍历字典键再取 `.id` 导致的两处错误已按代码阅读确认修正，书名作者拼接键也已移除。

`exist_book` 的类型注解仍写 `list[BookStore]`，实际传入字典值视图。当前函数使用的求长度、遍历操作都被值视图支持，因此这只是注解可调整，不列为运行阻断或额外完成条件。

**状态：嵌套字典方案已由用户实际代码采用，初始化和取值遗漏已按阅读确认修正（2026-10-15）。** 计划与辅助说明同步该容器选择，不改变 UUID 字符串 ID 和接口业务要求；第四轮的更新、删除、排序问题分别记录，不将旧错误标为仍存在。未运行接口或测试。

</details>

[返回速查](../MISTAKES.md#mistake-30)

---

<a id="mistake-31"></a>

## 31. PATCH 手动调用异步查询路由，却传了依赖函数并忽略路径 ID

**先记住：** 当前用户对象与依赖函数不同；异步函数调用先得到协程；资源 ID 应从路径取得。

*已按代码阅读确认修正 · 2026-10-15 答疑后的复查*

<details>
<summary>展开案例：按执行顺序区分协程、参数、模型和路径的问题</summary>

**发现时的真实代码，main.py：**

```python
@app.patch("/books/{book_id}", response_model=BookPublic)
async def update_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)],
    book: BookUpdate,
):
    """修改某个书本信息"""
    store_book = get_book(get_current_user, book_id=book.id)
    store_book_model = BookUpdate(**store_book)
    update_data = book.model_dump(exclude_unset=True)
    update_item = store_book_model.model_copy(update=update_data)
    books_dict[current_user.id][book.id] = jsonable_encoder(update_item)
    return update_item
```

**触发示例：** 路径为 `/books/book-A`，请求体提交 `{"id":"book-A","title":"Python 入门","author":"张三","status":"reading"}`。其中 `book-A` 是说明用的 ID 占位；真实代码使用 UUID 字符串。此输入刻意补齐当前模型要求的字段，避免先被案例 15 阻断。

**第一处会发生的错误，静态推导：** `get_book` 是 `async def`，调用但没有等待，`store_book` 得到协程而不是书本。下一行 `BookUpdate(**store_book)` 会因 `**` 后不是映射对象发生 `TypeError`，当前 PATCH 无法完成。此时协程中的查询还没有执行。

**只补 await 仍不够：** 传入的是 `get_current_user` 这个函数，而不是参数 `current_user` 中已解析出的 `UserPublic` 对象；查询函数访问 `current_user.id` 时会因实际为函数而失败。直接调用路由不会让 FastAPI 自动替普通调用解析依赖。即使等待并传对了用户，`get_book` 返回 `BookStore` 模型，也不能当作普通映射用 `**` 展开；从模型读取数据与从字典展开字段需要分清。

**另一个独立错误是资源定位：** 装饰器有 `{book_id}`，函数却没有接收 `book_id`。查询、写回都使用请求体 `book.id`。如果路径为 A、请求体 id 为 B，在修复上面调用错误后，仍会按 B 处理，路径表达的目标资源被忽略。客户端不应通过更新体重新指定资源 ID。

**建议改法，尚未采用：** 函数明确接收路径 `book_id: str`，用已解析的 `current_user.id` 和路径 ID 在内存中取原 `BookStore`，处理不存在的情况。当前可以直接沿用单本查询中的字典取值过程；第五轮再按计划抽取普通辅助函数。不要为了复用几行查询而直接调用路由。随后合并更新数据、校验、查重、写回，见案例 15、16、25。

**状态：待修改。** 以上为静态执行顺序分析，没有执行函数、模型或请求。原现场保留，后续用户修改后再追加实际修正。

</details>

<details>
<summary>2026-10-15 答疑时复看：路径与取值已修正，不存在判断用了错误变量</summary>

**实际修正代码摘录：**

```python
# update_book 现在接收 book_id: str，并使用如下取值：
user_books = books_dict.get(current_user.id, {})
store_book = user_books.get(book_id)
if not book:
    raise HTTPException(status_code=404, detail="图书不存在")
# 后续仍访问 store_book.title 等字段。
```

**已修正：** 不再直接调用异步查询路由；使用已解析的用户对象和路径 ID 查找、写回；不再对协程或模型直接做 ** 展开。

**剩余错误：** `book` 是请求体模型，而非查询结果，判断它不能发现 `store_book` 为 None。假设当前书单不存在目标 ID，且输入不与其他书重复，后面读取 `store_book.title` 会因实际为 None 而报错；预期应返回 404。应改为 `if store_book is None:`。此为静态推导，未运行接口。

**状态：部分修正，目标不存在处理仍待修改。** 输入和存储问题继续见 15、16。

</details>

<details>
<summary>2026-10-15 答疑后复查：已检查实际查询结果</summary>

**用户实际修正：**

```python
user_books = books_dict.get(current_user.id, {})
store_book = user_books.get(book_id)
if store_book is None:
    raise HTTPException(status_code=404, detail="图书不存在")
```

PATCH 明确接收路径 book_id，使用已解析的 current_user 限定内层字典；缺少记录时在读取原模型字段前返回 404。直接调用异步路由、传依赖函数、展开协程/模型及错误判断请求体的问题均已移除。状态：已按代码阅读确认修正；未执行请求。其他用户的书本 ID 不在本用户字典中，也走此 404 分支。

</details>

[返回速查](../MISTAKES.md#mistake-31)

---

<a id="mistake-32"></a>

## 32. DELETE 删除了模型，却声明布尔响应，也没有返回 204

**先记住：** `pop()` 返回被删除的值；计划要求的成功结果是 `204` 空响应。

*已按代码阅读确认修正 · 2026-10-15 删除接口复查*

<details>
<summary>展开案例：记录已经删除，响应却因类型不一致而失败</summary>

**发现时的真实代码：**

```python
@app.delete("/books/{book_id}", response_model=bool)
async def delete_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    """删除某个书本"""
    user_books = books_dict.get(current_user.id, {})
    return user_books.pop(book_id, False)
```

**触发条件：** 当前用户已成功创建一本书，调用该 ID 的删除接口。`user_books` 的值是 `BookStore`，因此 `pop()` 会先移除记录，再返回被删除的模型，不是 `True`。

**静态推导的结果：** FastAPI 随后按 `response_model=bool` 校验响应，实际模型不符合布尔输出，导致响应校验错误，预期为服务端错误；但记录已在此之前删除。再次删除同一个 ID 时，`pop(..., False)` 又会返回默认值 `False`，当前路由以默认 `200` 返回它，同样不是计划的 `204` 空响应。未运行这些请求。

**根因：** 把“是否完成删除”与 `dict.pop()` 的返回值混为一谈；响应模型和成功状态也没有采用计划中的删除约定。FastAPI 的[响应模型校验](https://fastapi.tiangolo.com/tutorial/response-model/)发生在路由返回后，[204 响应](https://fastapi.tiangolo.com/tutorial/response-status-code/)不应带响应体。

**建议改法，尚未采用：** 按当前用户范围找到目标记录并处理不存在情况，删除成功后明确返回 `204` 空响应，去掉 `response_model=bool`。不能只把装饰器状态改为 204，却仍保留要求响应体的布尔模型或返回被删除对象。

**状态：待修改。** 范围限定在当前用户书单这一点保留，不将其误记为能删除别人的记录。

</details>

<details>
<summary>2026-10-15 答疑时复看：已返回 bool，但状态码和缺失处理仍未完成</summary>

当前实际返回改为 `return bool(user_books.pop(book_id))`，装饰器仍为 `response_model=bool`。原“模型作为布尔响应导致校验失败”已消除，但成功仍为 200 加布尔响应，不符合计划的 204 空响应。另因 pop 不再提供默认值，缺少 ID 时会抛出 KeyError，而不是明确的不存在处理。这些结论来自阅读，没有执行删除。状态：部分修正，仍待修改；旧错误现场保留。

**答疑后复查：** 上述删除代码仍未变化。具体触发包括不存在的 ID、已经删过的 ID，以及仅存在于别人书单的 ID；都在当前用户内层字典的无默认值 pop 处发生 KeyError，不能自动得到“图书不存在”。建议先按当前用户查找并显式处理不存在，再删除；成功应去掉布尔响应模型，返回 204 空响应。此项未代改业务实现，也未发请求。

</details>

<details>
<summary>2026-10-15 删除接口复查：已显式处理不存在，成功为 204 空响应</summary>

**用户实际修正代码，main.py 的 delete_book：**

```python
@app.delete("/books/{book_id}", status_code=204)
async def delete_book(
    current_user: Annotated[UserPublic, Depends(get_current_user)], book_id: str
):
    """删除某个书本"""
    user_books = books_dict.get(current_user.id, {})
    book = user_books.get(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="图书不存在")
    user_books.pop(book_id)
```

**为何有效：** 查询范围仍限定当前用户；不存在、已删除或仅属于其他用户的 ID，都会在 pop 前走 404 分支，不再抛出 KeyError。找到记录才删除。装饰器已移除布尔响应模型并声明 204；函数末尾没有返回值，隐式返回 None，不再返回模型或 bool。

**关于空响应的核对：** 本轮静态阅读了本地安装的 FastAPI `routing.py`，普通返回值构建响应后，对不允许响应体的状态码会设置 `response.body = b""`。因此当前 204 写法不必额外构造 Response 对象，也不必为此再改代码。这是源码阅读结论，没有启动应用或发送请求。

**状态：已按代码阅读确认修正。** 旧错误和中间修正均保留；第三、第四轮当前按练习计划未发现剩余必改问题，不表示运行测试通过。

</details>

[返回速查](../MISTAKES.md#mistake-32)

---

<a id="mistake-33"></a>

## 33. 列表沿用字典插入顺序，没有按 UUID 字符串排序

**先记住：** 字典的插入顺序，不等于 ID 字符串升序。

*已按代码阅读确认修正 · 2026-10-15*

<details>
<summary>展开案例：随机 UUID 的创建先后与字符串大小没有对应关系</summary>

**发现时的真实代码：**

```python
@app.get("/books", response_model=list[BookPublic])
async def get_books(current_user: Annotated[UserPublic, Depends(get_current_user)]):
    """获取全部书本信息"""
    return list((books_dict.get(current_user.id, {})).values())
```

**输入背景与推导：** 假设先插入 ID `f0000000-0000-4000-8000-000000000001` 的记录，再插入 `10000000-0000-4000-8000-000000000002` 的记录。这两个 ID 仅作说明；目前使用 `uuid4()` 也可能出现后创建的 ID 字符串更小的情况。当前 `.values()` 会先给出 `f...` 再给出 `1...`，而计划要求 ID 字符串升序，应先返回 `1...`。

**根因：** 转成 `list` 只收集值，不会自动排序。按 UUID 字符串排序是已明确写入第四轮的要求，不表示按创建时间排序，也不要求新增时间字段。

**建议改法，尚未采用：** 返回前按每个模型的 `id` 排序，例如局部表达式 `sorted(user_books.values(), key=lambda b: b.id)`。空字典仍得到空列表；继续声明公开响应模型。

**状态：待修改。** 当前只返回当前用户记录、无记录返回 `[]`、公开字段过滤，这三点已按阅读确认；本条仅记录缺失排序。未运行请求。

</details>

<details>
<summary>2026-10-15 答疑时复看：已按 ID 排序</summary>

**用户实际修正：** `return sorted((books_dict.get(current_user.id, {})).values(), key=lambda b: b.id)`。

该表达式收集当前用户模型并按字符串 ID 升序排列，无记录时得到空列表。状态：已按代码阅读确认修正；未运行接口，不代表整轮完成。

</details>

[返回速查](../MISTAKES.md#mistake-33)

---

