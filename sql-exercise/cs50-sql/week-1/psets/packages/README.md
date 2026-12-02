# Packages, Please：寻找失踪包裹

[官方题目](https://cs50.harvard.edu/sql/psets/1/packages/) · [Week 1 练习入口](../README.md)

## 问题背景

你是波士顿的一名邮务工作人员，负责帮市内客户查找没有按预期送达的信件和包裹。大多数邮件最终都能送达，偶尔却会出现需要调查的失踪件。

客户只能提供他们知道的线索。你需要结合配送数据库 `packages.db`，查明失踪件的实际去向、地点类型以及包裹内容。每个案件具体要回答的问题，以下文案件说明和 [answers.txt](answers.txt) 为准。

## 数据库与文件

| 文件 | 用途 |
|---|---|
| `packages.db` | 配送数据库，包含地址、配送员、包裹和扫描记录 |
| [log.sql](log.sql) | 记录三个案件中运行过的查询及调查思路 |
| [answers.txt](answers.txt) | 在现有六个英文问题后填写最终结论 |
| [schema.sql](schema.sql) | 导出的表结构，仅供查看，无需执行 |

从项目根目录进入练习并以只读方式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-1/psets/packages
sqlite3 -readonly packages.db
```

## 表结构

数据库用四张表记录配送过程：地址、配送员、包裹和扫描事件。每条扫描事件记录某名配送员在某个地点取走或放下某件包裹。

```mermaid
flowchart LR
    A["addresses：地址"] -->|"id → from_address_id：寄出地址"| P["packages：包裹"]
    A -->|"id → to_address_id：原定收件地址"| P
    P -->|"id → package_id"| S["scans：扫描事件"]
    A -->|"id → address_id：实际扫描地点"| S
    D["drivers：配送员"] -->|"id → driver_id"| S
```

> **注意**：`packages.to_address_id` 只是**原定收件地址**，不一定是包裹最终到达的位置；实际流转必须结合 `scans` 表的地点、动作和时间判断。

### `addresses`

| 字段 | 含义 |
|---|---|
| `id` | 地址编号 |
| `address` | 街道地址原文（门牌号 + 街道名） |
| `type` | 地点类型：`Residential`（住宅）、`Business`（商业场所）、`Warehouse`（仓库）、`Police Station`（警察局） |

### `drivers`

| 字段 | 含义 |
|---|---|
| `id` | 配送员编号 |
| `name` | 配送员的名（first name） |

### `packages`

| 字段 | 含义 |
|---|---|
| `id` | 包裹编号 |
| `contents` | 包裹物品描述（数据库英文原文） |
| `from_address_id` | 寄出地址编号，对应 `addresses.id` |
| `to_address_id` | 原定收件地址编号，对应 `addresses.id` |

### `scans`

| 字段 | 含义 |
|---|---|
| `id` | 扫描事件编号 |
| `driver_id` | 执行扫描的配送员编号，对应 `drivers.id` |
| `package_id` | 被扫描的包裹编号，对应 `packages.id` |
| `address_id` | 扫描发生的地址编号，对应 `addresses.id` |
| `action` | 扫描动作：`Pick`（取走）或 `Drop`（放下/交付） |
| `timestamp` | 扫描日期和时间 |

## 题目要求

调查过程与结论同样重要。在 `log.sql` 对应的官方案件分隔注释下保留每步查询，并在每条查询上方用 `--` 写明查询目的或中间判断；每个案件可包含多条 SQL，不要求一条完成。

```sql
-- 说明这一步想确认的线索，以及查询目的
```

找到结论后，在 `answers.txt` 对应英文问题的冒号后填写答案。**不要修改已有英文问题、顺序或空行，也不要添加其他行**；地址、地点类型、物品描述和配送员姓名一律使用数据库英文原文。

### 失踪的贺信（The Lost Letter）

第一位顾客 Anneke 来到柜台，告诉你：

> 我叫 Anneke，住在 `900 Somerville Avenue`。前不久，我从那里寄出一封特别的信，收信人是我的朋友 Varsha。她搬到了城北的 `2 Finnegan Street`，正要开始新生活——那个地址第一次填写时可真不太好写对！信里是一段祝贺她乔迁的问候，像是我用纸送去的一个拥抱。你能帮我看看，信有没有到她那里吗？

> **提示**：原题把信称为 `congratulatory note`（祝贺便笺），未必与 `contents` 全文逐字一致；顾客口述的 `2 Finnegan Street` 也保留原拼写，请通过查询核实。

在 `-- *** The Lost Letter ***` 下记录查询，并在 `answers.txt` 填写：

- `At what type of address did the Lost Letter end up?`：信最终到了哪种类型的地点？
- `At what address did the Lost Letter end up?`：那个地点的具体地址是什么？

### 蹊跷的配送（The Devious Delivery）

第二位顾客是一位从外地来的神秘访客，他对你说：

> 你好，邮务先生。你或许还记得，我前不久从 Fiftyville 来过，把一个箱子交到你们手里，请你们低调处理。我的同伴等这件包裹已经有一阵子了，它却像长了翅膀一样不见了。能帮我查清这件事吗？恐怕它没有寄件地址。至于是什么东西嘛，它能让某个人洗澡时多一点……“嘎嘎”声，你懂我的意思吧。

> **提示**：两处核心英文线索是没有 `“From” address`（寄件地址），以及洗澡时的 `quack`（鸭子叫声）；`Fiftyville` 是访客来处，不是数据库中的波士顿街道地址。

在 `-- *** The Devious Delivery ***` 下记录查询，并在 `answers.txt` 填写：

- `At what type of address did the Devious Delivery end up?`：包裹实际最终停留的地点属于哪种类型？
- `What were the contents of the Devious Delivery?`：包裹里是什么物品？

> **澄清**：这里的 `end up` 指包裹的**实际最终去向**，需结合 `scans` 的时间和取放动作确认，不能直接取 `packages.to_address_id`。

### 被遗忘的礼物（The Forgotten Gift）

第三位顾客住在邮局附近，曾给孙女寄过一份礼物：

> 打扰一下。我大约两周前给住在 `728 Maple Place` 的孙女寄了一份惊喜礼物。现在已经过了预计送达日期整整七天，她却还在等。我有些担心，不知道包裹去了哪里。我怎么也想不起里面装了什么，只知道那是我满满的心意。能帮我找找吗？我是从自己位于 `109 Tileston Street` 的家里寄出的。

在 `-- *** The Forgotten Gift ***` 下记录查询，并在 `answers.txt` 填写：

- `What are the contents of the Forgotten Gift?`：礼物里是什么物品？
- `Who has the Forgotten Gift?`：目前是谁持有这份礼物？

> **注意**：“大约两周前”“超过预计送达日期七天”是故事中的相对时间，不是相对于做题当天，不要换算成当前日期去筛选历史记录。

## 运行与自测

进入 SQLite 后可调整显示并逐次运行日志：

```text
.headers on
.mode column
.tables
.schema
.read log.sql
.quit
```

更多本地命令见[练习入口](../README.md#使用-sqlite3-自测)。本套调查题没有统一的结果行列数，自测重点核对三项：

- 三个案件的查询均放在对应分隔段落内，注释能说清调查逻辑。
- 结论由数据库记录直接支持，区分了原定目的地、实际扫描地点及后续流转。
- `answers.txt` 保留原有六个英文问题与结构，答案均为数据库英文原值。

## 来源与许可

本说明根据 [CS50 / Harvard University 官方题目](https://cs50.harvard.edu/sql/psets/1/packages/)与随题数据库整理。官方注明波士顿街道名称取自 [Geographic.org](https://geographic.org/streetview/usa/ma/suffolk/boston.html)，其余地址组合、人物、包裹及情节均为虚构。

课程题目、原图示关系及本中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
