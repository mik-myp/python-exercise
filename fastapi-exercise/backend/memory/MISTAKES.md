# FastAPI 错题复习入口

本页优先保留高频和可迁移的概念。详细案例是历史学习资料，不代表当前代码仍有相同问题；当前问题以最新检查为准。

## 高频复习

- **先分清模型、字典和列表。** [模型、字典与转换](mistakes/concepts.md#mistake-34)、[声明模型却存字典](mistakes/registration-login.md#mistake-01)、[转成字典后仍用属性](mistakes/registration-login.md#mistake-07)。
- **输入、内部存储和公开响应不是同一种模型。** 参考[查询直接返回存储模型](mistakes/books.md#mistake-26)，响应只暴露需要公开的字段。
- **查询、查重和保存使用同一份规范化值。** 参考[查重去空白但保存没去](mistakes/registration-login.md#mistake-05)和[注册、登录规则不一致](mistakes/registration-login.md#mistake-06)。
- **PATCH 区分字段未传与显式空值，并把最终结果写回。** 参考[部分更新](mistakes/books.md#mistake-15)和[更新后没有写回](mistakes/books.md#mistake-16)。
- **ID 的类型和用途保持一致。** 参考[创建后按 ID 查不到](mistakes/books.md#mistake-14)、[JWT 的 sub 类型](mistakes/registration-login.md#mistake-08)和[令牌主体查询](mistakes/registration-login.md#mistake-13)。
- **认证通过不等于拥有资源。** 修改或删除前同时按当前用户和路径 ID 定位，参考[PATCH 取书与路径定位](mistakes/books.md#mistake-31)。
- **响应状态与响应体保持一致。** 参考[创建成功状态码](mistakes/books.md#mistake-29)和[DELETE 的 204 空响应](mistakes/books.md#mistake-32)。
- **命令入口异常时检查虚拟环境路径。** 参考[`fastapi` 脚本指向旧目录](mistakes/concepts.md#mistake-35)。

<details>
<summary>完整历史索引（需要时展开）</summary>

<a id="auth"></a>

## 模型与输入

- <a id="mistake-01"></a>**[01 · 声明存模型，实际存字典](mistakes/registration-login.md#mistake-01)**  
  类型标注不会转换数据；存入和读取时要使用同一种表示。

- <a id="mistake-02"></a>**[02 · 把模型字段写进参数类型](mistakes/registration-login.md#mistake-02)**  
  参数类型写 `UserCreate`，取值时才写 `user.username`。

- <a id="mistake-03"></a>**[03 · 把整份字典当作位置参数](mistakes/registration-login.md#mistake-03)**  
  构造普通模型用具名字段或 `**data`；校验字典可用 `model_validate`。

- <a id="mistake-04"></a>**[04 · 字符串缺少业务约束（书本场景已修正）](mistakes/registration-login.md#mistake-04)**  
  书名、作者已补回 `min_length=1`，去空白后的空字符串会被拒绝。

- <a id="mistake-05"></a>**[05 · 查重去了空白，保存却没去](mistakes/registration-login.md#mistake-05)**  
  函数里的局部赋值不会修改调用方；查询和保存必须使用同一个值。

- <a id="mistake-06"></a>**[06 · 注册和登录处理用户名不一致](mistakes/registration-login.md#mistake-06)**  
  注册模型的规则不会自动应用到登录表单，两边需要保持一致。

- <a id="mistake-07"></a>**[07 · 转成字典后仍使用 .id](mistakes/registration-login.md#mistake-07)**  
  `model_dump()` 得到字典，之后要用 `["id"]`，或直接读取原模型。

<a id="jwt"></a>

## 登录与 JWT

- <a id="mistake-08"></a>**[08 · 把整个用户对象放进 sub](mistakes/registration-login.md#mistake-08)**  
  `sub` 使用字符串标识；解码不会恢复自己的 Pydantic 模型。

- <a id="mistake-09"></a>**[09 · 过期声明的名字和值都写错](mistakes/registration-login.md#mistake-09)**  
  键名是 `exp`，值表示到期时刻；`timedelta` 只表示时长。

- <a id="mistake-10"></a>**[10 · 验证过期，却没要求声明存在](mistakes/registration-login.md#mistake-10)**  
  字段存在时检查它，与要求字段必须存在，是两项配置。

- <a id="mistake-11"></a>**[11 · 所有认证失败都说“已过期”](mistakes/registration-login.md#mistake-11)**  
  共用异常的文案要覆盖签名无效、用户不存在等不同原因。

- <a id="mistake-12"></a>**[12 · 只给一处 401 补了响应头](mistakes/registration-login.md#mistake-12)**  
  每个手动创建的异常各自配置，不会自动共享 `headers`。

- <a id="mistake-13"></a>**[13 · 直接复制公开的签名密钥](mistakes/registration-login.md#mistake-13)**  
  使用自己的秘密；同一实例签发和验证时共用同一份密钥。

<a id="books"></a>

## 书单问题

- <a id="mistake-14"></a>**[14 · 创建和查询使用不同类型的 ID（已修正）](mistakes/books.md#mistake-14)**  
  当前采用用户选定的 `str(uuid4())`；生成值、模型字段与查询参数统一为字符串。

- <a id="mistake-15"></a>**[15 · PATCH 仍要求创建时的必填字段（已修正）](mistakes/books.md#mistake-15)**  
  已支持可省略输入、只提取已提交字段、拒绝显式 null，空更新返回原记录。

- <a id="mistake-16"></a>**[16 · 更新写回与模型存储不一致（已修正）](mistakes/books.md#mistake-16)**  
  当前从完整记录合并、校验并保存 BookStore，保留 ID 与归属；历史现场仍保留。

- <a id="mistake-17"></a>**[17 · 把 filter 当列表，直接切片或求长度（本轮已修正）](mistakes/books.md#mistake-17)**  
  用户已先转为列表再求长度；`any()` 只作可选简化。

- <a id="mistake-18"></a>**[18 · 把 skip 当页码，约束也写错](mistakes/books.md#mistake-18)**  
  跳过条数用 `[skip:skip + limit]`；数值上界用 `le`。

- <a id="mistake-25"></a>**[25 · 书名、作者组合查重（创建与更新均已修正）](mistakes/books.md#mistake-25)**  
  更新已检查合并后的最终组合，排除自身，冲突发生在写回之前。

- <a id="mistake-26"></a>**[26 · 查询直接返回存储模型（配置已修正）](mistakes/books.md#mistake-26)**  
  创建、单本查询和列表已声明公开响应模型，限制内部归属字段输出。

- <a id="mistake-27"></a>**[27 · 额外输入的处理选择（已解释）](mistakes/books.md#mistake-27)**  
  计划不强制额外字段返回 422；不采用客户端的 ID 和归属即可，撤回必须使用 forbid 的要求。

- <a id="mistake-28"></a>**[28 · 作者长度限制的取舍（可选建议）](mistakes/books.md#mistake-28)**  
  计划要求非空，没有规定上限；更宽的作者长度是建议，不作为必改问题。

- <a id="mistake-29"></a>**[29 · 创建成功状态码仍为默认值（已修正）](mistakes/books.md#mistake-29)**  
  创建路由已显式设置 `status_code=201`。

- <a id="mistake-30"></a>**[30 · 书本容器与索引如何选择（已采用，转换遗漏已修正）](mistakes/books.md#mistake-30)**  
  当前使用用户 ID → 书本 ID → 模型，初始化与创建、查询取值已同步。

- <a id="mistake-31"></a>**[31 · PATCH 取书与路径定位（已修正）](mistakes/books.md#mistake-31)**  
  已使用当前用户与路径 ID 取值，并以 store_book is None 判断不存在。

- <a id="mistake-32"></a>**[32 · DELETE 返回与状态码不符合约定（已修正）](mistakes/books.md#mistake-32)**  
  已在删除前处理不存在，成功使用 204 空响应，不再返回模型或 bool。

- <a id="mistake-33"></a>**[33 · 列表没有按 ID 字符串排序（已修正）](mistakes/books.md#mistake-33)**  
  当前已使用 sorted(..., key=lambda b: b.id)，原遗漏与实际修正均保留。

<a id="concepts"></a>

## 概念答疑

- <a id="mistake-19"></a>**[19 · Annotated 和 Field 是什么关系](mistakes/concepts.md#mistake-19)**  
  `Annotated` 附加元数据，`Field` 提供字段配置，两者可以一起用。

- <a id="mistake-20"></a>**[20 · 何时使用位置参数或关键字参数](mistakes/concepts.md#mistake-20)**  
  看具体函数签名；不能按模型字段顺序推断调用方式。

- <a id="mistake-21"></a>**[21 · 字典里的 UUID 为什么没变](mistakes/concepts.md#mistake-21)**  
  外层对象类型和字段值类型分开看；Python 字典不等于 JSON 文本。

- <a id="mistake-22"></a>**[22 · 两个认证头分别由谁发送](mistakes/concepts.md#mistake-22)**  
  `Authorization` 在请求中携带令牌，`WWW-Authenticate` 在响应中说明认证方案。

- <a id="mistake-23"></a>**[23 · 空的 Field() 是否需要保留](mistakes/concepts.md#mistake-23)**  
  没有额外配置时可直接写类型；这属于可选简化。

- <a id="mistake-24"></a>**[24 · tokenUrl 是否会创建登录接口](mistakes/concepts.md#mistake-24)**  
  它声明取令牌的地址，实际登录路由仍需自己实现。

- <a id="mistake-34"></a>**[34 · 从 TypeScript 理解模型、字典与转换](mistakes/concepts.md#mistake-34)**<br>
  从 JS／TS 对照模型和字典；先固定输入、存储、输出约定，再按具体动作选择转换方法。

- <a id="mistake-35"></a>**[35 · fastapi 脚本存在却无法启动（环境已重建）](mistakes/concepts.md#mistake-35)**<br>
  虚拟环境脚本可能仍指向旧目录；本次已清空重建环境，并确认命令入口恢复。

<a id="lookup"></a>

## 按现象找

- `uv run fastapi dev` 报无法启动、找不到文件：看 **35**。

- 报“没有属性”：看 **01、07、21**。
- 注册正常、登录找不到用户：看 **05、06**。
- JWT 编码或验证不符合预期：看 **08–10、13**。
- PATCH 只传状态却报缺字段：看 **15**；进入函数后报错：看 **31**。
- 更新后数据没变化，或后续创建报没有属性：看 **16**。
- 删除报错但记录已消失：看 **32**；列表顺序不符合约定：看 **33**。
- 创建后查询不到：看 **14**；书名、作者可以为空：看 **04**。
- 不知道该用模型、字典还是列表，或何时转换：看 **34**。

</details>

阅读旧案例的日期、状态和模拟示例说明见[错题资料阅读说明](mistakes/README.md)。只有反复出现、尚未解决或具有迁移价值的问题才需要新增或更新案例。
