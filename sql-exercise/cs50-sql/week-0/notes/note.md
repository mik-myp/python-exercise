# Week 0 · Querying（查询）

## 数据库、SQL 与结果中的一行

关系型数据库用表组织数据：**一行是一条记录，一列是一个属性**。SQL（结构化查询语言）用于操作数据，本周学习其中的查询。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

图中 `title`（书名）和 `author`（作者）共同描述一本书；[图片来源与许可](images/README.md)。

本周使用 SQLite，数据库保存在文件中，无需另启服务器；MySQL、PostgreSQL 等系统的 SQL 细节可能不同。[^course]

查询前先确定结果要表达什么：

| 需要的结果 | 选择 |
|---|---|
| 符合条件的书籍明细 | 选列、筛选行 |
| 每本书舍入后的评分 | 逐行表达式 |
| 一批书的平均评分、总票数 | 聚合 |
| 不重复的出版社名称 | 去重 |

**先确定结果中一行代表什么，再选操作。** 有数字不等于要聚合：每本书的评分是明细，所有书的平均分才是统计。

## 打开数据库与认识示例表

从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-0/lecture-source
sqlite3 -readonly longlist.db
```

`-readonly` 只读打开。本周 `longlist.db` 是单表版，与 Week 1 结构不同；见[课堂资料](../lecture-source/README.md)。

```text
.headers on
.mode column
.tables
.schema longlist
```

依次为显示列标题、按列排版、列出表、查看结构；`.quit` 退出。点命令不加分号，SQL 以分号结束。[^cli]

`longlist` 有 78 本国际布克奖 2018—2023 年入围书籍，评分和票数来自 Goodreads。

| 字段 | 含义 |
|---|---|
| `"isbn"` | 书籍版本编号，本库中不重复 |
| `"title"`、`"author"`、`"translator"` | 书名、作者、译者；译者可能缺失 |
| `"publisher"`、`"format"` | 出版社、装帧，如 `'hardcover'`（精装） |
| `"published"`、`"year"` | 出版日期（`YYYY-MM-DD` 文本）、入围年份 |
| `"pages"`、`"rating"`、`"votes"` | 页数、评分、评分票数 |

`"year" = 2023` 指 2023 年入围，不等于 2023 年出版。[^course]

## SQL 中的名字和值

| 内容 | 写法 | 示例 |
|---|---|---|
| 表名、列名、别名（标识符） | 双引号 | `"longlist"`、`"title"` |
| 字符串 | 单引号 | `'hardcover'` |
| 数字 | 不加引号 | `2023`、`4.0` |
| 关键字、函数名 | 统一大写 | `SELECT`、`COUNT` |

**`"title"` 读取列值，`'title'` 是固定文本。** 关键字不区分大小写；字符串比较取决于比较规则。[^keywords][^expressions]

## SELECT、FROM 与 LIMIT：选列和截取明细

**`FROM`** 指定来源表，**`SELECT`** 选择列或表达式；`*` 表示全部列，多列按书写顺序输出。

```sql
SELECT *
FROM "longlist";

SELECT "title"
FROM "longlist";

SELECT "title", "author"
FROM "longlist";
```

三条都返回 78 行，只改变输出列；相同作者不会自动合并。[SELECT 源码](../lecture-source/0-SELECT.sql)。

只想浏览少量记录，用 **`LIMIT`** 限制返回行数：

```sql
SELECT "title"
FROM "longlist"
LIMIT 10;
```

**没有 `ORDER BY` 就不保证顺序**；`LIMIT 10` 只限制行数，不代表前十名。[LIMIT 源码](../lecture-source/1-LIMIT.sql)。[^select]

## WHERE：筛选行与组合条件

只看 2023 年入围书籍，用 **`WHERE`** 保留满足条件的行；筛选列不必出现在输出中。

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" = 2023;
```

返回 13 本书。`WHERE` 只保留条件为真的行，假或 `NULL` 均被排除。[WHERE 源码](../lecture-source/2-WHERE.sql)。

| 运算符 | 含义 |
|---|---|
| `=` | 等于 |
| `!=`、`<>` | 不等于 |
| `<`、`>` | 小于、大于，不含相等 |
| `<=`、`>=` | 小于等于、大于等于 |
| `AND` | 两个条件都为真 |
| `OR` | 至少一个条件为真 |
| `NOT` | 取反；`NOT NULL` 仍是 `NULL` |

要查仅 2022 年或 2023 年入围、且不是精装的书：

```sql
SELECT "title", "year", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

26 本候选书中，排除精装后剩 24 本；仍是书籍明细。

**`AND` 比 `OR` 优先，混用时加括号。** 去掉括号，装帧条件只约束 2023 年；`OR` 两侧都要写完整比较。

**条件判断同一行**：`"year" = 2022 AND "year" = 2023` 不可能成立。`!= 'hardcover'` 等价于 `NOT ("format" = 'hardcover')`；本表默认文本等值比较区分大小写。[组合条件源码](../lecture-source/5-compound.sql)。[^expressions][^datatype]

## NULL：判断有没有记录值

**`NULL`** 表示缺失、未知或不适用，不等于 `0` 或空字符串 `''`。检查缺失用 **`IS NULL`**，检查有值用 **`IS NOT NULL`**：

```sql
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL
ORDER BY "title", "isbn";

SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NOT NULL;
```

第一条返回：

| title | translator |
|---|---|
| The Enlightenment of The Greengage Tree | NULL |
| The Perfect Nine | NULL |

这里只能说“未记录译者”，不能断言现实中没有译者；第二条返回另 76 本书。命令行可能把 `NULL` 显示为空白。

**`= NULL`、`!= NULL` 都不能判断缺失**；`NULL = NULL` 也不为真。普通比较和取反不会把未知变成真，因此 `!= 'hardcover'` 也排除装帧缺失的行。[NULL 源码](../lecture-source/3-NULL.sql)。[^expressions]

## IN：同一字段接受一组值

**`IN`** 可替代同一字段的一串等值 `OR`；`NOT IN` 排除这些值。

```sql
SELECT "title", "year"
FROM "longlist"
WHERE "year" IN (2022, 2023);

SELECT "title", "year"
FROM "longlist"
WHERE "year" NOT IN (2022, 2023);
```

分别返回 26 本和 52 本。**`NOT IN` 的名单含 `NULL` 时要小心**：如 `2021 NOT IN (2022, NULL)` 得到未知，该行不会保留。[^expressions]

名单也可由查询提供，见 Week 1 子查询。

## LIKE：按文本模式筛选

只知道标题中的片段时用 **`LIKE`**；模式匹配整个文本，表达“包含”需在两侧加 `%`。

| 模式 | 匹配范围 |
|---|---|
| `'%love%'` | 包含 love；`%` 代表零个或多个字符 |
| `'The%'` / `'The %'` | The 开头 / The 加空格开头 |
| `'P_re'` | 四个字符，P 开头、re 结尾；`_` 恰好代表一个字符 |

```sql
SELECT "title"
FROM "longlist"
WHERE "title" LIKE '%love%'
ORDER BY "title", "isbn";

SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'P_re';
```

结果：第一条返回 `Die, My Love`、`Love in the Big City`、`Love in the New Millennium`、`More Than I Love My Life`；第二条返回 `Pyre`。

空格参与匹配；`'The%'` 也可能匹配 Their，`'%love%'` 不要求 love 是独立单词。

SQLite 内置 `LIKE` 默认只对 ASCII 英文字母忽略大小写。[LIKE 源码](../lecture-source/4-LIKE.sql)。[^expressions]

## 范围与日期：写清端点

**`BETWEEN ... AND ...` 包含两端**，下面覆盖 2019、2020、2021、2022 四个入围年份，等价于 `"year" >= 2019 AND "year" <= 2022`：

```sql
SELECT "title", "year"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

仅 2019 年或 2022 年用 `IN (2019, 2022)`。`< 300` 不含 300，“至少”用 `>=`。[范围源码](../lecture-source/6-range.sql)。

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
WHERE "rating" > 4.0 AND "votes" > 10000;
```

上例保留同时达标的书籍，不求平均或总和。`BETWEEN` 不会自动交换上下界。[^expressions]

本表出版日期格式统一，文本顺序与日期先后一致：

```sql
SELECT "title", "published"
FROM "longlist"
WHERE "published" BETWEEN '2019-01-01' AND '2019-12-31'
ORDER BY "published", "title", "isbn";
```

返回 14 行：出版日期为 2019 年 1 月 1 日至 12 月 31 日，含两端；带时间的字段还需考虑结束当天的覆盖。[日期源码](../lecture-source/7-dates.sql)。[^date]

## ORDER BY 与 OFFSET：排序后截取

**`ORDER BY`** 指定先后，`ASC` 升序（默认），`DESC` 降序；多项从左到右比较，前项相同才比较后项。

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC, "title" ASC, "isbn" ASC
LIMIT 10;
```

返回十本书，前三本为：

| title | rating | votes |
|---|---|---|
| The Eighth Life | 4.52 | 16350 |
| A New Name: Septology VI-VII | 4.5 | 479 |
| The Other Name: Septology I-II | 4.19 | 1245 |

**方向分别生效**：`ORDER BY "rating", "votes" DESC` 是评分升序、票数降序。`LIMIT 10` 可能截断并列，不是前十个不同评分。

排序只重排明细；本例用书名、ISBN 决定同值顺序。所有排序项均相同的行仍不保证先后。

分页用 **`OFFSET`** 跳过开头的行：

```sql
SELECT "title"
FROM "longlist"
ORDER BY "title", "isbn"
LIMIT 10 OFFSET 10;
```

跳过 10 行，再取最多 10 行。分页需稳定排序；SQLite 默认升序时 `NULL` 在前，文本顺序取决于比较规则。[排序源码](../lecture-source/8-ORDER%20BY.sql)。[^select][^datatype]

## 逐行表达式与 AS：计算每本书的值

**表达式**计算值；`ROUND(数值, 位数)` 四舍五入。逐本舍入评分，仍保留书籍明细：

```sql
SELECT "title", "rating", ROUND("rating", 1) AS "rounded_rating"
FROM "longlist"
WHERE "year" = 2023
ORDER BY "title", "isbn"
LIMIT 3;
```

| title | rating | rounded_rating |
|---|---|---|
| A System So Magnificent It Is Blinding | 3.62 | 3.6 |
| Boulder | 3.77 | 3.8 |
| Is Mother Dead | 3.76 | 3.8 |

**`ROUND` 不合并行**，去掉 `LIMIT` 仍有 13 行；它返回数值，不保证固定显示位数。`AS` 只命名结果列，不改原表。[^functions][^select]

## 聚合：统计一批书

要把多行算成统计结果，用**聚合函数**；不分组时，整批输入汇总成一行。

| 函数 | 统计对象 | 没有可统计值时 |
|---|---|---|
| `AVG(列)` | 非空数值的平均值 | `NULL` |
| `MIN(列)`、`MAX(列)` | 非空值中的最小、最大值 | `NULL` |
| `SUM(列)` | 非空数值的总和 | `NULL` |
| `COUNT(*)` | 全部记录 | `0` |
| `COUNT(列)` | 该列非空的记录，重复值照计 | `0` |

### 样本范围与逐行计算

```sql
SELECT AVG("rating")
FROM "longlist";

SELECT ROUND(AVG("rating"), 2) AS "average rating"
FROM "longlist"
WHERE "year" = 2023;
```

全表平均约 `3.7537`；只统计 2023 年的 13 本书，得到 `3.79`：

```text
13 个评分 → AVG 得到一个平均值 → ROUND 舍入 → 一行统计
```

**`WHERE` 决定样本，`LIMIT` 截取结果**；加 `LIMIT 3` 不会只算三本。`AVG` 跳过空值，不按票数自动加权。[^aggregate]

缺失值不当作零；平均值的分母是有评分的记录数。

### 多项统计与 COUNT 的区别

```sql
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "with_translator",
       MIN("rating") AS "lowest_rating",
       MAX("rating") AS "highest_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

| books | with_translator | lowest_rating | highest_rating | total_votes |
|---|---|---|---|---|
| 78 | 76 | 3.05 | 4.52 | 604173 |

`COUNT("translator")` 数有译者信息的书，不是不同译者人数；`SUM("votes")` 加票数，`COUNT("votes")` 只数非空记录。

无匹配行时，普通明细返回零行；不分组聚合仍返回一行，`COUNT` 为 `0`，表中其他函数为 `NULL`。[聚合源码](../lecture-source/9-aggregate.sql)。[^select][^aggregate]

### 最高值与最高记录

要最高评分用 `MAX`；要一本最高评分书的明细，排序取一行：

```sql
SELECT MAX("rating") AS "highest_rating"
FROM "longlist";

SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC, "title" ASC, "isbn" ASC
LIMIT 1;
```

前者给 `4.52`；后者给 `The Eighth Life | 4.52 | 16350`。**并列时 `LIMIT 1` 只取一本**；全部并列明细需用 Week 1 的子查询。[^bare]

`MAX("title")` 比较文本顺序，不是求最长书名。[^aggregate]

## DISTINCT：明确去重对象

**`DISTINCT`** 对选出的整行结果去重；列不同，比较对象也不同：

```sql
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

得到 33 个出版社、60 个“年份、出版社”组合；同一出版社在不同年份仍是不同组合。去重不统计各出版社的书数。

要数不同出版社，把 `DISTINCT` 放到 `COUNT` 内部：

```sql
SELECT COUNT(*) AS "book_records",
       COUNT("publisher") AS "publisher_values",
       COUNT(DISTINCT "publisher") AS "publishers"
FROM "longlist";
```

| book_records | publisher_values | publishers |
|---|---|---|
| 78 | 78 | 33 |

依次是记录数、非空值数、不同非空值数。`SELECT DISTINCT COUNT("publisher") FROM "longlist";` 仍得 `78`，因为先计数，再对统计结果去重。

译者同理：76 条非空记录，64 个不同字段值；一个字段里若有多个姓名，去重不会把它们拆开。

`SELECT DISTINCT` 把多个 `NULL` 合为一行；`COUNT(DISTINCT 列)` 不计 `NULL`。[^select][^aggregate]

## 综合对照：同一批书，明细还是统计

只看 2023 年入围且评分大于 4.0 的书，先列明细，再改成统计：

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
WHERE "year" = 2023 AND "rating" > 4.0
ORDER BY "rating" DESC, "votes" DESC, "title" ASC, "isbn" ASC
LIMIT 5;

SELECT COUNT(*) AS "books",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist"
WHERE "year" = 2023 AND "rating" > 4.0;
```

| 明细：title | rating | votes |
|---|---|---|
| Still Born | 4.14 | 7647 |
| Time Shelter | 4.05 | 3142 |
| Pyre | 4.04 | 1302 |

| 统计：books | average_rating | total_votes |
|---|---|---|
| 3 | 4.08 | 12091 |

**同样的条件，明细保留三本书，聚合汇总成一行。** `> 4.0` 不含恰好 4.0 分。

第二条无需排序、截取书籍：需求已从“显示哪些书”变为“这批书的统计”。

| 需求进一步变化 | Week 1 的操作 |
|---|---|
| 每个年份各算一个平均值 | 分组 |
| 筛选条件依赖另一查询的结果 | 子查询 |
| 按关系匹配其他表的记录 | JOIN（连接） |
| 比较两份查询名单 | 集合运算 |

这些操作可以组合，见 [Week 1 笔记](../../week-1/notes/note.md)。

## 子句书写顺序与逻辑过程

方括号表示可选部分，不是 SQL 字符：

```text
SELECT [DISTINCT] 列或表达式 [AS 别名], ...
FROM 表
[WHERE 条件]
[ORDER BY 排序项]
[LIMIT 行数 [OFFSET 跳过行数]];
```

逻辑上可读成：

```text
来源 → 筛选行 → 逐行计算或整体聚合 → 结果去重 → 排序 → 跳过、截取
```

**这是理解语义的顺序，不是实际执行步骤**。聚合值不能直接放在 `WHERE` 中筛选；函数内部的 `DISTINCT` 处理该函数的输入。[^select]

## 官方资料

本文依据 CS50 / Harvard University 官方课程资料进行中文整理，复用部分查询示例和插图；图片来源见[图片说明](images/README.md)，完整示例见[课堂源码](../lecture-source/README.md)。课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；SQLite 文档用于核对语义。

[^course]: [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
[^keywords]: [SQLite · SQL Keywords](https://www.sqlite.org/lang_keywords.html)
[^select]: [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
[^expressions]: [SQLite · SQL Language Expressions](https://www.sqlite.org/lang_expr.html)
[^datatype]: [SQLite · Datatypes：文本比较规则](https://www.sqlite.org/datatype3.html#collating_sequences)
[^aggregate]: [SQLite · Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)
[^bare]: SQLite 对聚合查询的裸列（未聚合、未分组的列）有特殊取值规则，仍不能据此取得全部并列记录，见 [SELECT · Bare columns](https://www.sqlite.org/lang_select.html#bareagg)。
[^functions]: [SQLite · Built-in Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html)
[^cli]: [SQLite · Command Line Shell](https://www.sqlite.org/cli.html)
[^date]: [SQLite · Date And Time Functions](https://www.sqlite.org/lang_datefunc.html)
