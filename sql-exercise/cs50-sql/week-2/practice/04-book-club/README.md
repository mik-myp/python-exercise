# 读书会资料：同名不是同一个人

## 问题背景

**本套 8 题均为 AI 拟题，作品和人物数据全部虚构。** 读书会需要记录书、作者及每本书的署名顺序。一名作者可以写多本书，一本书可以由多人共同署名。同名作者必须保留不同身份，标题相同但 ISBN 不同的图书也要分别保存。

“规范化”在这里指把不同对象的信息分开存放，避免同一位作者的资料跟着每本书重复。只练习 Week 2 的设计与约束，并复习 Week 0/1 的连接、分组和成员筛选。

## 练习文件

- `design.md`、`schema.sql`：第一、二题的空白作答文件。
- `seed.sql`：第三题的固定合法数据脚手架，尚未学习 `INSERT` 也可直接使用。
- `probes/`：第四题的独立约束探针，完成后自动回滚。
- `1.sql`、`2.sql`、`3.sql`：第五至七题的空白查询文件。
- `answers.md`：第八题的空白解释文件。

不提供目标数据库、DDL 答案或查询参考结果。关联表必须由你建好。

## 数据库规则

表与列名必须与下面一致，只创建列出的字段。文本使用默认比较规则，未另行规定的文本不额外限制空字符串。普通 SQLite 表即可；外键使用默认的立即检查，不要求删除级联。

### 作者 `authors`

一行是一名作者，不以姓名判断身份。

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `name` | `TEXT`，非空，允许同名，无默认值 |
| `country` | `TEXT`，允许 `NULL`，省略时为 `NULL`，无唯一要求；本题不校验国家代码 |
| `contact_email` | `TEXT`，允许 `NULL`，非空值唯一，省略时为 `NULL` |

### 图书 `books`

一行是一份按 ISBN 区分的图书资料，不按标题合并。

| 列 | 声明类型与要求 |
|---|---|
| `id` | `INTEGER`，单列主键 |
| `title` | `TEXT`，非空，允许同名，无默认值 |
| `isbn` | `TEXT`，非空、唯一，无默认值；这里的虚构编号不做真实 ISBN 校验 |
| `publication_year` | `INTEGER`，允许 `NULL`，省略时为 `NULL`；非空时须在 `1900` 至 `2100` 之间，含两端 |

出版年份本题只练习范围约束与空值行为，不另加存储类别检查；不要用空字符串代替未知年份。

### 署名 `book_authors`

一行是某本书的一位署名作者，保存关系自身的信息。

| 列 | 声明类型与要求 |
|---|---|
| `book_id` | `INTEGER`，非空，引用 `books.id` |
| `author_id` | `INTEGER`，非空，引用 `authors.id` |
| `credit_order` | `INTEGER`，非空，仅允许整数 `1`、`2`、`3`、`4`、`5`，无默认值；数字越小，署名越靠前 |

`book_id` 与 `author_id` 共同组成组合主键，不增设额外编号。同一本书同一作者只能出现一次；同一本书不能让两名作者占用相同署名顺序，所以还须保证书编号与署名顺序的组合唯一。不同书可以都从顺序 `1` 开始；顺序允许有间隔，不要求连续。

允许作者暂时没有任何书，允许图书尚未录入作者；不要为无作者图书插入“未知作者”假记录，不在一本书的某个文本字段中用逗号拼接多人姓名。

## 作答要求

### 第一题：拆开对象与关系

在 `design.md` 说明各表一行代表什么，以及为什么作者资料、图书资料和署名关系需要分开。具体回答：若作者改联系邮箱，把邮箱复制到每本书会有什么问题？为什么 `authors.name` 和 `books.title` 都不应唯一？署名顺序为什么属于关联表，而不是作者本人？

### 第二题：自行建表

在 `schema.sql` 创建三个表，落实主键、非空、外键、唯一、范围和空值规则。不要复制 `name`、`title` 到署名表，也不要额外要求一本书必须立即有作者。写清两组不同组合所承担的唯一性职责，注意组合主键并不能替代显式非空要求。

### 第三题：导入并核对资料

完成建表后，在新空库导入 `seed.sql`。自行核对表数量，确认同名作者、同名图书可以分别存在，未知年份使用 `NULL`，零关联作者和零关联图书也保留下来。检查省略的 `country`、`contact_email`、`publication_year` 符合所要求的默认行为。

只需在命令行做临时数据检查；固定数据不可因查询不方便而删改。

### 第四题：逐个验证约束

逐个运行“自测”列出的探针。除了观察非法写入被拒绝，还应验证同名但不同编号、空邮箱、空年份以及不同书重复署名顺序都可以合法存在。每个文件在一次独立事务中回滚，不留下新增资料。

遇到预期不符时修正自己的 `schema.sql`，用新空库重建后再测，不要修改脚手架消除错误。

### 第五题：未知出版年份的署名资料

写入 `1.sql`。只查看 `publication_year` 为 `NULL` 的图书。一行代表**一本符合条件的书与一位作者的署名关系**；如果该书还没有作者，也必须为它保留一行，作者相关字段为 SQL 的 `NULL`。

依次输出图书编号（别名 `book_id`）、`title`、作者编号（别名 `author_id`）、作者姓名（别名 `author_name`）、`credit_order`，共五列。按图书编号升序，再按署名顺序升序，最后按作者编号升序。保留全部结果，不限数量；无作者的那一行直接保留空字段，不写 `'NULL'` 或“未知作者”。

提示：先从需要保留的对象出发，再考虑关联。这里保留的是署名明细，不需要先按标题分组。

### 第六题：每位作者的图书数

写入 `2.sql`。一行代表**一名作者的图书数量**，包括尚无图书的作者，数量为 `0`。

依次输出作者编号（别名 `author_id`）、`name`、图书数量（别名 `book_count`），共三列。同一本书对该作者只计一次，是否合著不影响计数；不要把标题相同但编号不同的书合并。按 `book_count` 降序，再按作者编号升序；并列全部保留，不限数量。

提示：先确认按谁的身份分组，再决定应该数哪个关联字段；输出的非聚合列明确参与分组，不能依赖 SQLite 的分组裸列。不要为了取作者姓名再连接一份全部合著作者，扩大计数对象。

### 第七题：某作者的合著者名单

写入 `3.sql`。找出与作者编号为 `1` 的林青共同署名过至少一本书的**其他作者**。姓名相同的编号 `2` 是另一个人，不能替代编号 `1` 作为目标。

一行代表**一名符合条件的合著者**；即使与目标合作过不止一本书，也只出现一次，排除目标作者本人。依次输出作者编号（别名 `author_id`）、`name`、`country`，共三列。国家信息为空时保留 `NULL`。按作者编号升序，不限数量。

提示：中间候选对象先是目标作者的书，再是这些书关联的其他作者。对外只需要一份作者名单，而不是全部合作配对；子查询成员筛选或恰当去重均可，不限定写法。

### 第八题：解释身份、顺序与空关联

在 `answers.md` 回答以下具体问题：

1. 两名叫林青的作者为什么不能按姓名互换？两本同名书为什么不能仅按标题去重？
2. 组合主键防止什么重复，书编号与署名顺序的唯一约束又防止什么不同的重复？为什么同一作者在不同书上都排第一可以成功？
3. 为什么只写年份范围检查不等于禁止 `NULL`？这里允许未知年份，作者姓名却不允许 `NULL`，两者业务意义有何不同？
4. 第五题无作者图书为什么还能有一行，而第六题无图书作者的数量却应为零？第七题为什么不能把合作次数当成输出行数？

## 使用方式

先完成第二题，把自己的建表语句写入 `schema.sql`。从项目根目录执行：

```sh
cd sql-exercise/cs50-sql/week-2/practice/04-book-club
sqlite3 practice.db
```

进入 SQLite 后逐行执行以下命令；点命令不要加分号：

```text
PRAGMA foreign_keys=ON;
PRAGMA foreign_keys;
.read schema.sql
.tables
.schema
.read seed.sql
.headers on
.mode box
```

确认外键开关返回 `1`；确认所有目标表及约束确实存在，才导入数据。**空白作答文件运行时没有报错，不代表完成或通过**。`seed.sql` 不是幂等脚本：重复导入会碰到重复键，不能借用忽略冲突的写法掩盖问题。每次重建请退出 SQLite 后使用另一个不存在的数据库文件名，再依次建表、导入一次；保留已有数据库供自己比较。

外键必须在**每次连接**时开启；探针已自带开关。第四题按下面清单一次读入一个文件，例如：

```text
.read probes/01-duplicate-author-id.sql
```

每个探针都只有一次写入，用 `BEGIN` 与 `ROLLBACK` 包住，结束后不保留该次写入。它们是本题提供的边界测试脚手架，不要求学习本周之外的事务编程，也不要修改探针来适应漏掉的约束。应在没有未提交操作的连接中运行；读完一个再运行下一个。**标为“失败”的探针报预期约束错误才是符合要求，出现这种错误不表示测试过程失败**；其他语法错误、找不到表或列、锁定错误均不算通过。

写好三份查询后再分别执行：

```text
.read 1.sql
.read 2.sql
.read 3.sql
.quit
```

## 自测

固定数据导入后应为：`authors` 6 行、`books` 6 行、`book_authors` 10 行。可用 `.tables`、`.schema` 和自己编写的计数查询检查。下表只是 AI 拟题经本地验证的形状；列名、完整内容和排序还须逐项对照题意，不能只看行列数。

| 查询 | 预期行数 | 预期列数 |
|---|---:|---:|
| 第 5 题 / `1.sql` | 2 | 5 |
| 第 6 题 / `2.sql` | 6 | 3 |
| 第 7 题 / `3.sql` | 3 | 3 |

本套共 **28 个独立探针**，正向边界和非法写入分开文件；都应在导入原始固定数据后运行。省略默认字段的成功探针配合 `.schema` 核对默认定义；固定数据也有省略默认字段的记录，可自行检查。

| 探针文件 | 预期 | 单独核对的规则 |
|---|---|---|
| [`01-duplicate-author-id.sql`](probes/01-duplicate-author-id.sql) | 失败 | 作者编号不能重复 |
| [`02-null-author-name.sql`](probes/02-null-author-name.sql) | 失败 | 作者姓名不能为空 |
| [`03-same-author-name.sql`](probes/03-same-author-name.sql) | 成功 | 不同作者可以同名 |
| [`04-duplicate-email.sql`](probes/04-duplicate-email.sql) | 失败 | 非空联系邮箱不能重复 |
| [`05-omitted-optional-fields.sql`](probes/05-omitted-optional-fields.sql) | 成功 | 允许省略国家与邮箱，且已有空邮箱不妨碍新增 |
| [`06-duplicate-book-id.sql`](probes/06-duplicate-book-id.sql) | 失败 | 图书编号不能重复 |
| [`07-null-book-title.sql`](probes/07-null-book-title.sql) | 失败 | 图书标题不能为空 |
| [`08-same-book-title.sql`](probes/08-same-book-title.sql) | 成功 | 不同编号与不同藏书号的书可以同名 |
| [`09-duplicate-isbn.sql`](probes/09-duplicate-isbn.sql) | 失败 | 图书的指定唯一编号不能重复 |
| [`10-null-isbn.sql`](probes/10-null-isbn.sql) | 失败 | 图书的指定唯一编号不能为空 |
| [`11-unknown-year.sql`](probes/11-unknown-year.sql) | 成功 | 允许显式空出版年份 |
| [`12-omitted-year.sql`](probes/12-omitted-year.sql) | 成功 | 省略年份时采用空值 |
| [`13-year-below-minimum.sql`](probes/13-year-below-minimum.sql) | 失败 | 一八九九年早于允许范围 |
| [`14-year-above-maximum.sql`](probes/14-year-above-maximum.sql) | 失败 | 二一零一年晚于允许范围 |
| [`15-minimum-year.sql`](probes/15-minimum-year.sql) | 成功 | 允许一九零零年边界 |
| [`16-maximum-year.sql`](probes/16-maximum-year.sql) | 成功 | 允许二一零零年边界 |
| [`17-duplicate-author-pair.sql`](probes/17-duplicate-author-pair.sql) | 失败 | 同一本书同一作者不能重复，即使换署名顺序 |
| [`18-duplicate-credit-position.sql`](probes/18-duplicate-credit-position.sql) | 失败 | 同一本书不能把一个署名顺序分给不同作者 |
| [`19-same-position-other-book.sql`](probes/19-same-position-other-book.sql) | 成功 | 同一作者可在不同书中使用相同署名顺序 |
| [`20-missing-book.sql`](probes/20-missing-book.sql) | 失败 | 署名不能引用不存在的书 |
| [`21-missing-author.sql`](probes/21-missing-author.sql) | 失败 | 署名不能引用不存在的作者 |
| [`22-null-book-key.sql`](probes/22-null-book-key.sql) | 失败 | 组合主键中的书编号不能为空 |
| [`23-null-author-key.sql`](probes/23-null-author-key.sql) | 失败 | 组合主键中的作者编号不能为空 |
| [`24-null-credit-order.sql`](probes/24-null-credit-order.sql) | 失败 | 署名顺序不能为空 |
| [`25-credit-order-below-minimum.sql`](probes/25-credit-order-below-minimum.sql) | 失败 | 零不是允许的署名顺序 |
| [`26-credit-order-above-maximum.sql`](probes/26-credit-order-above-maximum.sql) | 失败 | 六超过允许的署名顺序 |
| [`27-fractional-credit-order.sql`](probes/27-fractional-credit-order.sql) | 失败 | 小数不在允许的整数顺序集合中 |
| [`28-maximum-credit-order.sql`](probes/28-maximum-credit-order.sql) | 成功 | 允许最大署名顺序五，并允许之前的位置空缺 |

## 来源与致谢

本套情境、题目和全部人物、商品或作品数据均为 **AI 原创拟题、虚构数据**，不是 CS50 官方 Pset，也不表示学习者已经完成 Week 2。知识范围对照 [CS50 SQL Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)，课程由 CS50 / Harvard University 提供，课程资料许可见 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本套未复制课堂数据或官方作业题目。

SQLite 行为核对：[建表与约束](https://sqlite.org/lang_createtable.html)、[外键及逐连接启用](https://sqlite.org/foreignkeys.html)、[类型亲和性](https://sqlite.org/datatype3.html)。普通表中的组合主键需显式阻止键列为 `NULL`；可空 `UNIQUE` 列允许多个 `NULL`；`CHECK` 不能单独替代 `NOT NULL`。这里只使用 Week 2 的设计、建表与约束，以及 Week 0/1 的查询，不要求触发器、CTE、窗口函数或 ORM。
