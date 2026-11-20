# Python 全栈与 AI 应用知识全景

最近更新：2026-11-19

用这页按问题找讲义。表中的顺序表示怎样串起概念；阶段安排和验收见[学习路线](学习路线.md)，从当前学习接续见[学习背景](学习背景.md)。

## SQL：从结果到数据结构

| 想查什么 | 先后关系 | 正文 |
|---|---|---|
| 一行是什么、哪些列该输出 | 先区分明细、整批统计和唯一组合，再选输出列、表达式或 `DISTINCT` | [结果中的一行](sql-exercise/cs50-sql/week-0/notes/note.md#1-数据库sql-与一行)、[聚合与去重](sql-exercise/cs50-sql/week-0/notes/note.md#6-聚合与去重) |
| 条件为何少选或多选 | 先看 `NULL`、比较、范围和通配符，再看 `AND`／`OR` 的组合 | [筛选、空值、模式与范围](sql-exercise/cs50-sql/week-0/notes/note.md#3-筛选空值模式与范围) |
| 前几名、并列与别名 | 先定义排序和同值取舍，再截取；区分列值与输出名称 | [排序与截取](sql-exercise/cs50-sql/week-0/notes/note.md#4-排序与截取)、[表达式与 AS](sql-exercise/cs50-sql/week-0/notes/note.md#5-逐行表达式与-as)、[子句书写顺序](sql-exercise/cs50-sql/week-0/notes/note.md#7-子句书写顺序) |
| 多表为什么重复或丢行 | 先认关系与匹配键，再看连接形成的组合及未匹配行；把 `ON` 和 `WHERE` 分开检查 | [关系与键](sql-exercise/cs50-sql/week-1/notes/note.md#2-三种关系与-er-图)、[连接与结果粒度](sql-exercise/cs50-sql/week-1/notes/note.md#5-join把两边字段配成结果) |
| 用子查询还是集合运算 | 区分单值、一列候选名单和两个查询的整行对比；遇空值回查 `NOT IN` | [子查询与 IN](sql-exercise/cs50-sql/week-1/notes/note.md#4-子查询与-in)、[集合运算](sql-exercise/cs50-sql/week-1/notes/note.md#6-集合运算比较两个查询结果) |
| 一组怎么算、什么时候筛 | 先确定原始行和连接粒度，再分组、选择 `COUNT` 口径、筛组；并列取值先看题意 | [GROUP BY 与 HAVING](sql-exercise/cs50-sql/week-1/notes/note.md#7-group-by-与-having)、[方法选择速查](sql-exercise/cs50-sql/week-1/notes/note.md#方法选择速查) |
| 一行应该存哪个事实 | 先区分实体、关系与事件，再定义自然键／代理键、复合键及关系可选性 | [规范化](sql-exercise/cs50-sql/week-2/notes/note.md#1-规范化与关系)、[主外键与组合规则](sql-exercise/cs50-sql/week-2/notes/note.md#3-主键外键与组合规则) |
| 如何保证数据有效 | 从类型亲和性进入 `NOT NULL`、`UNIQUE`、`CHECK` 和 `DEFAULT`；约束组合按业务要求选择 | [建表与类型](sql-exercise/cs50-sql/week-2/notes/note.md#2-create-table-与类型)、[列约束](sql-exercise/cs50-sql/week-2/notes/note.md#4-列约束与刷卡事件) |
| 怎么改结构并保留数据 | 先在副本验证旧数据和引用，再加列、重命名或删列；应用迁移另看版本化流程 | [ALTER TABLE](sql-exercise/cs50-sql/week-2/notes/note.md#5-alter-table)、[S4 的迁移安排](学习路线.md#s4--项目载体基座含-s4b-alembic-实操) |
| 怎样写入、清洗和自动记录 | 先辨别数据来源、目标行及单条语句的写入边界；再选外键删除动作、软删除或触发器 | [写入与自动编号](sql-exercise/cs50-sql/week-3/notes/note.md#1-插入与自动编号)、[导入与转存](sql-exercise/cs50-sql/week-3/notes/note.md#3-csv-导入与查询转存)、[删除与外键](sql-exercise/cs50-sql/week-3/notes/note.md#4-删除与外键动作)、[更新](sql-exercise/cs50-sql/week-3/notes/note.md#5-更新)、[触发器与软删除](sql-exercise/cs50-sql/week-3/notes/note.md#6-触发器) |
| 怎样复用、优化或保护查询 | 把正确性和访问路径分开；事务边界再衔接多连接；跨数据库重新核对类型和权限 | [Week 4 视图与 CTE](sql-exercise/cs50-sql/week-4/notes/note.md)、[Week 5 索引](sql-exercise/cs50-sql/week-5/notes/note.md#1-数据模型与观察方法)、[事务与竞态](sql-exercise/cs50-sql/week-5/notes/note.md#5-事务与-acid)、[Week 6 方言与权限](sql-exercise/cs50-sql/week-6/notes/note.md) |

遇到自连接、`EXISTS`、条件聚合或窗口函数时可另查 [SQLite SELECT](https://www.sqlite.org/lang_select.html)、[表达式](https://www.sqlite.org/lang_expr.html)、[聚合函数](https://www.sqlite.org/lang_aggfunc.html)与[窗口函数](https://www.sqlite.org/windowfunctions.html)。按需查阅，不据此扩大本周必学范围。

## SQLAlchemy：从 SQL 到对象与事务

| 想查什么 | 前置与后续关系 | 正文 |
|---|---|---|
| 一条 SQL 怎么从 Python 到数据库 | Python 驱动 → Engine、连接 → 语句和 Result | [执行与观察](sqlalchemy-exercise/阶段1/01-执行与观察.md#从-sql-文本到结果对象) |
| 声明为何没改变已有表 | 表结构和模型映射 → `create_all()` 边界 → 数据库约束 | [结构映射](sqlalchemy-exercise/阶段1/02-结构映射.md#元数据如何描述一张表)、[阶段 2 约束](sqlalchemy-exercise/阶段2/02-结构约束与迁移.md#为什么模型不自动修改已有表) |
| 对象何时写入、为什么失败后还要回滚 | 连接事务 → Session 状态与 flush → 提交或回滚 → 新 Session 核对 | [写路径](sqlalchemy-exercise/阶段1/03-写路径与事务.md)、[失败恢复](sqlalchemy-exercise/阶段1/07-失败与恢复.md#约束失败后必须显式回滚)、[调用方事务](sqlalchemy-exercise/阶段2/03-事务边界与失败恢复.md#切片2提交位置放在调用方) |
| 选实体、部分列还是统计结果 | 先定一行和列形状 → 执行入口 → `scalar`、`scalars` 或 `Result` | [读路径](sqlalchemy-exercise/阶段1/04-读路径与结果形状.md#按结果形状选择读取方式)、[ORM、Core 和 SQL 选型](sqlalchemy-exercise/阶段2/06-ORM-Core-SQL选型.md) |
| 关系何时查询、关闭 Session 后为何不能读 | 外键与 JOIN → `relationship()` → 加载或过期 → N+1 与批量加载 | [关系表达](sqlalchemy-exercise/阶段1/05-关系表达.md)、[对象生命周期](sqlalchemy-exercise/阶段1/06-加载与对象生命周期.md#加载状态对照什么时候还需要查库)、[加载策略](sqlalchemy-exercise/阶段2/04-加载策略与查询成本.md#用-sql-核对指定的策略) |
| 查询多还是单条查询慢 | 先从日志观察 SQL 数量，再看数据库执行计划和索引取舍 | [索引与执行观察](sqlalchemy-exercise/阶段2/05-索引与执行观察.md#切片0--用-explain-看数据库准备怎样查询) |
| 换数据库还是换执行模型 | 类型与驱动差异 → PostgreSQL 方言行为 → 线程、同步等待和事件循环 | [双库对照](sqlalchemy-exercise/阶段1/08-双库与综合应用.md)、[PostgreSQL 与同步异步](sqlalchemy-exercise/阶段2/07-PostgreSQL与同步异步.md#先分清两个独立问题) |
| 怎样接进一个请求 | Python `yield` 和执行模型 → 依赖清理和 Session → 事务、响应与异常 | [阶段 3 导读](sqlalchemy-exercise/阶段3/README.md#模块目录)，具体讲解随学习补齐 |

## Python、Pydantic 与 FastAPI

| 想查什么 | 正文 |
|---|---|
| Python 函数、容器、异常、模块或对象 | [Python 官方教程](https://docs.python.org/zh-cn/3/tutorial/)；`yield` 回补可从[迭代器和生成器](https://docs.python.org/zh-cn/3/tutorial/classes.html#iterators)开始 |
| 必填、可省略、可空和字段约束 | [必填与默认值](pydantic-exercise/笔记/01-必填默认值与可空.md#先分清必填与可空)、[范围](pydantic-exercise/笔记/02-字段范围约束.md)、[限定值](pydantic-exercise/笔记/03-限定阅读状态.md)、[字符串](pydantic-exercise/笔记/04-字符串清理与长度.md) |
| 模型、Python 字典与 JSON 文本怎样转换 | [校验与序列化的结果形状](pydantic-exercise/笔记/01-必填默认值与可空.md#模型字典与-json-文本怎样区分) |
| 请求输入怎样变成公开输出 | [输入与公开模型](pydantic-exercise/笔记/05-用户输入与公开输出.md)、[嵌套输出](pydantic-exercise/笔记/06-书架嵌套输出.md)、[额外字段](pydantic-exercise/笔记/09-拒绝额外输入.md) |
| 部分更新为什么要区分省略与清空 | [提取已提交字段](pydantic-exercise/笔记/07-区分未提交与空值.md) → [合并和校验](pydantic-exercise/笔记/08-合并评分更新.md) → [写回](pydantic-exercise/笔记/11-更新并写回内存记录.md)；Schema 对照见[第 10 题](pydantic-exercise/笔记/10-状态可省略但不接受空值.md)和[第 12 题](pydantic-exercise/笔记/12-未提供标记与接口描述.md) |
| 如何使用接口依赖、请求模型和错误响应 | [FastAPI 请求体](https://fastapi.tiangolo.com/tutorial/body/)、[依赖](https://fastapi.tiangolo.com/tutorial/dependencies/)、[异步与同步](https://fastapi.tiangolo.com/async/)、[Memory 接口契约](fastapi-exercise/backend/API.md) |
| 密码验证、登录失败和令牌的区别 | [密码哈希](fastapi-exercise/backend/memory/笔记/01-密码哈希与验证.md) → [假哈希](fastapi-exercise/backend/memory/笔记/02-假哈希与登录失败.md) → [签名与密钥](fastapi-exercise/backend/memory/笔记/03-JWT签名与密钥.md) |
| JWT 怎样判断到期，字段何时必填 | [JWT 过期时间与必填字段](fastapi-exercise/backend/memory/笔记/04-JWT过期时间与必填字段.md) |
| 怎样从 JWT 找到当前用户 | [JWT 主体与当前用户](fastapi-exercise/backend/memory/笔记/05-JWT主体与当前用户.md) |
| 应用重启后怎样继续使用原签名密钥 | [从环境变量读取签名密钥](fastapi-exercise/backend/memory/笔记/06-从环境变量读取签名密钥.md) |
| 客户端怎样把令牌交给接口 | [Bearer 请求头](fastapi-exercise/backend/memory/笔记/07-Bearer请求头.md)，先区分凭证提取、JWT 验证与用户查找，再接 FastAPI 依赖 |
| 依赖怎样把结果交给路由 | [依赖返回值与路由参数](fastapi-exercise/backend/memory/笔记/08-依赖返回值与路由参数.md)，区分提供函数、返回值、参数类型与实际调用 |
| 依赖怎样拿到本次请求的头 | [依赖读取请求头](fastapi-exercise/backend/memory/笔记/09-依赖读取请求头.md)，连接 `Header` 的输入提取与 `Depends` 的返回值传递 |
| 认证失败时怎样停止路由并返回 401 | [依赖拒绝请求与 HTTPException](fastapi-exercise/backend/memory/笔记/10-依赖拒绝请求与HTTPException.md)，区分正常返回与抛出异常、响应正文与认证响应头 |
| 怎样从整个认证头取出令牌 | [手写 Bearer 凭证提取](fastapi-exercise/backend/memory/笔记/11-手写Bearer凭证提取.md)，先判断认证方式和非空凭证，再连接 JWT 验证 |
| FastAPI 的 Bearer 工具会交出什么 | [HTTPBearer 与凭证对象](fastapi-exercise/backend/memory/笔记/12-HTTPBearer与凭证对象.md)，区分依赖对象、结果对象及其凭证字符串 |
| 多个依赖怎样串起处理步骤 | [依赖也可以有依赖](fastapi-exercise/backend/memory/笔记/13-依赖也可以有依赖.md)，在依赖参数中声明子依赖，逐步传值并在异常时停止后续调用 |
| JWT 验证失败怎样变成 HTTP 401 | [JWT 验证失败转为 401](fastapi-exercise/backend/memory/笔记/14-JWT验证失败转为401.md)，用 `InvalidTokenError` 捕获令牌失败，再抛出带认证响应头的 HTTP 异常 |
| 路由怎样直接使用当前用户 | [当前用户依赖](fastapi-exercise/backend/memory/笔记/15-当前用户依赖.md)，验证后的 `sub` 交给用户查找，用户存在时才把记录交给路由 |
| 没有查询参数的接口怎样拒绝额外输入 | [正式应用入口与查询参数](fastapi-exercise/backend/memory/笔记/16-正式应用入口与查询参数.md)，用 `Query()` 指定模型输入来源，用空模型与 `extra="forbid"` 拒绝未知查询参数 |

后续 AI、RAG、Agent、部署等现有安排见[阶段总览](学习路线.md#二阶段总览)，待有对应资料时再补概念入口。
