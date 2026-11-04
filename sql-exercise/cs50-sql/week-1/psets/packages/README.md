# Packages, Please：寻找失踪包裹

[官方题目](https://cs50.harvard.edu/sql/psets/1/packages/) · [Week 1 练习入口](../README.md)

## 问题背景（Problem to Solve）

你是波士顿的一名邮务工作人员，负责帮助市内客户查找没有按预期送达的信件和包裹。大多数邮件最终都能送达，偶尔却会出现需要调查的失踪件。

客户只能提供他们知道的线索。你需要结合邮件配送服务的数据库 `packages.db`，查明失踪件目前的地址或所在位置、地点类型，以及包裹内容。每个案件具体要回答哪些问题，以后面的案件说明和 [answers.txt](answers.txt) 为准。

## 练习文件（Distribution Code）

官方练习文件已经下载到本目录：

| 文件 | 用途 |
|---|---|
| `packages.db` | 配送数据库，包含地址、配送员、包裹和扫描记录 |
| [log.sql](log.sql) | 记录三个案件中运行过的查询及调查思路 |
| [answers.txt](answers.txt) | 在现有六个问题后填写最终结论 |
| [schema.sql](schema.sql) | 从数据库导出的表结构，便于查看，无需执行建表 |

从项目根目录进入练习并打开数据库：

```sh
cd sql-exercise/cs50-sql/week-1/psets/packages
sqlite3 -readonly packages.db
```

课堂源码和其他练习的数据库不用于本题；这里无需重新下载或导入数据。

## 数据库结构（Schema）

数据库用四类记录表示配送过程：地址、配送员、包裹、扫描事件。扫描事件表示某名配送员在某个地点取走或放下某件包裹。

```mermaid
flowchart LR
    A["addresses：地址"] -->|"id → from_address_id：寄出地址"| P["packages：包裹"]
    A -->|"id → to_address_id：原定收件地址"| P
    P -->|"id → package_id"| S["scans：扫描事件"]
    A -->|"id → address_id：实际扫描地点"| S
    D["drivers：配送员"] -->|"id → driver_id"| S
```

这张图根据官方 ER 图和本地字段整理，箭头表示编号引用关系。**原定收件地址与实际扫描地点不是同一概念**：包裹不一定最终到达 `to_address_id` 对应的地址。

### addresses 表

| 字段 | 含义 |
|---|---|
| `id` | 地址编号 |
| `address` | 街道地址原文，例如门牌号加街道名 |
| `type` | 地址或地点的类型 |

本数据库的地点类型原值为 `Residential`（住宅）、`Business`（商业场所）、`Warehouse`（仓库）、`Police Station`（警察局）。中文用于解释；查询或填写英文结论时保留原值。

### drivers 表

| 字段 | 含义 |
|---|---|
| `id` | 配送员编号 |
| `name` | 配送员的名（first name） |

### packages 表

| 字段 | 含义 |
|---|---|
| `id` | 包裹编号 |
| `contents` | 包裹中的物品描述，保留数据库英文原文 |
| `from_address_id` | 寄出地址编号，对应 `addresses.id` |
| `to_address_id` | 原定收件地址编号，对应 `addresses.id`，不保证是最终所在地 |

### scans 表

| 字段 | 含义 |
|---|---|
| `id` | 扫描事件编号 |
| `driver_id` | 执行本次扫描的配送员编号，对应 `drivers.id` |
| `package_id` | 被扫描的包裹编号，对应 `packages.id` |
| `address_id` | 扫描发生的地址编号，对应 `addresses.id` |
| `action` | 动作：`Pick` 表示取走包裹，`Drop` 表示放下或交付包裹 |
| `timestamp` | 扫描的日期和时间 |

## 作答要求（Specification）

找出包裹的过程与结论同样重要。在 `log.sql` 中保留调查时运行的 SQL；每条查询上方用 `--` 注释，说明为什么查询，以及希望获得什么信息。也可以记录中间判断，便于复现调查过程。

```text
-- 说明这一步想确认的线索，以及查询目的
```

`log.sql` 已有三个官方案件分隔注释，把查询放在对应案件下。每个案件可以运行多条 SQL，不要求一条查询完成全部调查。

找到结论后，在 `answers.txt` 对应问题的冒号后填写答案。**不改动已有英文问题、顺序或空行，不添加其他行。** 地址、地点类型、物品描述和配送员姓名均使用数据库原文，不能用中文译名替代。

### 失踪的贺信（The Lost Letter）

第一位顾客 Anneke 来到柜台，告诉你：

> 我叫 Anneke，住在 `900 Somerville Avenue`。前不久，我从那里寄出一封特别的信，收信人是我的朋友 Varsha。她搬到了城北的 `2 Finnegan Street`，正要开始新生活——那个地址第一次填写时可真不太好写对！信里是一段祝贺她乔迁的问候，像是我用纸送去的一个拥抱。你能帮我看看，信有没有到她那里吗？

原文把信称为 `congratulatory note`（祝贺便笺）。这是客户描述的英文线索，不保证与 `contents` 中的完整物品描述逐字相同。客户口述的 `2 Finnegan Street` 也保留原文，不在题目中替你更正或推断地址。

在 `-- *** The Lost Letter ***` 下记录查询，找到后填写：

- `At what type of address did the Lost Letter end up?`：信最终到了哪种类型的地点？
- `At what address did the Lost Letter end up?`：那个地点的具体地址是什么？

### 蹊跷的配送（The Devious Delivery）

第二位顾客是一位从外地来的神秘访客，他对你说：

> 你好，邮务先生。你或许还记得，我前不久从 Fiftyville 来过，把一个箱子交到你们手里，请你们低调处理。我的同伴等这件包裹已经有一阵子了，它却像长了翅膀一样不见了。能帮我查清这件事吗？恐怕它没有寄件地址。至于是什么东西嘛，它能让某个人洗澡时多一点……“嘎嘎”声，你懂我的意思吧。

两处关键原文线索是：没有 `“From” address`（寄件地址），以及洗澡时多一点 `quack`（鸭子的“嘎嘎”声）。**保留线索供你调查，不在翻译中补出原题未给的完整物品名称或查询条件。** `Fiftyville` 是顾客提到的来处，不应擅自当作数据库中已经给定的街道地址。

在 `-- *** The Devious Delivery ***` 下记录查询，找到后填写：

- `At what type of address did the Devious Delivery end up?`：根据数据库最后记录的流转情况，包裹实际最终停留的地点属于哪种类型？
- `What were the contents of the Devious Delivery?`：包裹里是什么物品？

这里的 `end up` 问的是包裹的**实际最终去向**。`packages.to_address_id` 记录原定收件地址；实际是否送达那里、之后是否转移，需要结合扫描记录的时间和取放动作判断。这是对原题含义的澄清，不增加新的作答要求。

### 被遗忘的礼物（The Forgotten Gift）

第三位顾客住在邮局附近，曾给孙女寄过一份礼物：

> 打扰一下。我大约两周前给住在 `728 Maple Place` 的孙女寄了一份惊喜礼物。现在已经过了预计送达日期整整七天，她却还在等。我有些担心，不知道包裹去了哪里。我怎么也想不起里面装了什么，只知道那是我满满的心意。能帮我找找吗？我是从自己位于 `109 Tileston Street` 的家里寄出的。

在 `-- *** The Forgotten Gift ***` 下记录查询，找到后填写：

- `What are the contents of the Forgotten Gift?`：礼物里是什么物品？
- `Who has the Forgotten Gift?`：目前是谁持有这份礼物？

“大约两周前”“超过预计送达日期七天”是故事中的相对时间，不是相对于做题当天。题目没有提供绝对日期，不要把它们换算为当前日期去筛选固定历史数据。

## 使用方式（Usage）

进入本题 SQLite 后，可以先调整显示并查看结构：

```text
.headers on
.mode column
.tables
.schema
```

逐步调查时可以直接执行 SQL，之后保存到 `log.sql`；也可以保存后运行：

```text
.read log.sql
```

这会依次运行日志中的查询。用 `.quit` 退出 SQLite。更多本地操作见[练习入口](../README.md#可选使用-sqlite3-自测)。

## 自测（How to Test）

本套的调查过程没有统一的结果行列数。最终应完成 `answers.txt` 的六项结论，并确认：

- 三个案件的查询都位于相应日志段落，注释说明调查目的和判断过程。
- 结论能由数据库记录支持，区分了原定目的地、实际扫描地点和包裹后续流转。
- 六个英文问题及文件结构保持原样；答案保留数据库中的英文值。

可使用本地 `sqlite3` 或可视化客户端自测。完成后可以通知 AI 检查 `log.sql` 和 `answers.txt`，检查结果直接在对话中反馈。

## 来源与致谢（Acknowledgements）

中文根据 [CS50 / Harvard University 官方题目](https://cs50.harvard.edu/sql/psets/1/packages/)的完整情境与本地数据库整理，章节顺序保留官方主线；本地操作代替在线环境的下载、检查和提交步骤，未提供案件答案。

官方说明，波士顿街道名称取自 [Geographic.org](https://geographic.org/streetview/usa/ma/suffolk/boston.html)，其他地址组合、人物、包裹及情节均为虚构。题目、原图示关系及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
