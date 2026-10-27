# Week 0 · Querying（查询）

## 数据库、SQL 与结果中的一行

官方课堂先从一张“每行一本书”的表讲起：表中的一行是一条记录，一列是一个属性。比起只能逐条查找的表格，数据库更适合大量数据、频繁更新和按条件快速查询。

SQL（结构化查询语言）用来创建、读取、更新和删除数据库中的数据；本周只学习其中的读取，也就是查询。数据库管理系统（DBMS）是操作数据库的软件，SQLite、MySQL、PostgreSQL 是不同 DBMS。SQL 有标准，但各系统支持的语法和行为有差异；本周先按 SQLite 理解，后续迁移时再核对对应文档。

先看懂结果中的一行，再逐步加筛选、排序和统计。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

图中 `title`（书名）和 `author`（作者）共同描述一本书；[图片来源与许可](images/README.md)。

本周使用 SQLite：数据库保存在一个文件中，先用命令行打开，再围绕课堂书单学习选列、筛选、排序、计算和汇总。后续周次会看到同一个业务拆成多表后的变化。

查询前先确定结果要表达什么：

| 需要的结果 | 选择 |
|---|---|
| 符合条件的书籍明细 | 选列、筛选行 |
| 每本书舍入后的评分 | 逐行表达式 |
| 一批书的平均评分、总票数 | 聚合 |
| 不重复的出版社名称 | 去重 |

**先确定结果中一行代表什么，再选操作。** 有数字不等于要聚合：每本书的评分是明细，所有书的平均分才是统计。

## 课堂演示路线

官方课堂从一个单表 `longlist` 开始，先用 `SELECT` 看数据，再逐步加限制、条件、排序和统计。带编号的源码保留了这条路径；各主题文件都可以在同一个只读库中单独观察：

| 课堂阶段 | 源码 | 关键变化 |
|---|---|---|
| 先看有哪些列 | [0-SELECT](../lecture-source/0-SELECT.sql) | `*` 逐步换成一列或多列 |
| 少看几行 | [1-LIMIT](../lecture-source/1-LIMIT.sql) | 只截取结果行数 |
| 按条件筛选 | [2-WHERE](../lecture-source/2-WHERE.sql) | 保留满足条件的行 |
| 判断缺失 | [3-NULL](../lecture-source/3-NULL.sql) | 用 `IS NULL` / `IS NOT NULL` |
| 文本模式 | [4-LIKE](../lecture-source/4-LIKE.sql) | 用 `%` 和 `_` 描述模式 |
| 组合条件 | [5-compound](../lecture-source/5-compound.sql) | `AND`、`OR` 与括号 |
| 数值范围 | [6-range](../lecture-source/6-range.sql) | 比较运算符与 `BETWEEN` |
| 日期范围 | [7-dates](../lecture-source/7-dates.sql) | 统一格式的日期文本可按范围比较 |
| 排序后截取 | [8-ORDER BY](../lecture-source/8-ORDER%20BY.sql) | `ORDER BY` 与 `LIMIT` 配合 |
| 汇总统计 | [9-aggregate](../lecture-source/9-aggregate.sql) | 多行输入聚合成一行输出 |

目录中另一组不带编号的 `SELECT.sql`、`WHERE.sql` 等文件是官方压缩包保留的主题版本；下文路线以带编号版本为主，不重复展开两套文件。完整读取方式见[课堂源码说明](../lecture-source/README.md)。

### 源码阅读约定

本周所有查询都读同一个只读单表库，文件之间主要是主题顺序，不依赖前一个文件修改数据库。可在 `sqlite3 -readonly longlist.db` 中逐个 `.read`，也可按本文主题单独执行语句。课堂源码里有少量“错误思路 → 正确写法”的对照，尤其出现在默认升序与 `LIMIT` 的组合中；报错或结果不合预期时先读注释，确认它是不是刻意演示。

## 打开数据库与认识示例表

课堂先进入 SQLite 环境，再查看数据库里有什么。从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-0/lecture-source
sqlite3 -readonly longlist.db
```

`-readonly` 只读打开。

本周 `longlist.db` 是单表版，与 Week 1 结构不同；见[课堂资料](../lecture-source/README.md)。

```text
.headers on
.mode column
.tables
.schema longlist
```

| 点命令 | 作用 |
|---|---|
| `.headers on` | 显示列标题 |
| `.mode column` | 按列排版 |
| `.tables` | 列出表 |
| `.schema longlist` | 查看 `longlist` 的结构 |
| `.quit` | 退出 SQLite |

点命令不加分号，SQL 以分号结束。

`longlist` 有 78 本国际布克奖 2018～2023 年入围书籍，评分和票数来自 Goodreads。

| 字段 | 含义 |
|---|---|
| `"isbn"` | 书籍版本编号，本库中不重复 |
| `"title"` | 书名 |
| `"author"` | 作者 |
| `"translator"` | 译者，可能缺失 |
| `"publisher"` | 出版社 |
| `"format"` | 装帧，如 `'hardcover'`（精装） |
| `"published"` | 出版日期，以 `YYYY-MM-DD` 文本保存 |
| `"year"` | 入围年份 |
| `"pages"` | 页数 |
| `"rating"` | 评分 |
| `"votes"` | 评分票数 |

`"year" = 2023` 指 2023 年入围，不等于 2023 年出版。

## SQL 中的名字和值

进入 SQLite 后，先区分“对象名”和“值”：表名、列名是标识符，字符串是数据值。课堂查询统一用双引号包标识符、单引号包字符串，避免把书名误当成列名。

| 内容 | 写法 | 示例 |
|---|---|---|
| 表名、列名、别名（标识符） | 双引号 | `"longlist"`、`"title"` |
| 字符串 | 单引号 | `'hardcover'` |
| 数字 | 不加引号 | `2023`、`4.0` |
| 关键字、函数名 | 统一大写 | `SELECT`、`COUNT` |

**`"title"` 读取列值，`'title'` 是固定文本。**

关键字不区分大小写，字符串比较则取决于比较规则。

## SELECT、FROM 与 LIMIT：选列和截取明细

源码：[0-SELECT.sql](../lecture-source/0-SELECT.sql)、[1-LIMIT.sql](../lecture-source/1-LIMIT.sql)。

课堂先从 `SELECT *` 看到全部列，再逐步减少输出列；当结果仍然太多时，引入 `LIMIT` 截取行数。

- **`FROM`**：指定来源表。
- **`SELECT`**：选择列或表达式；`*` 表示全部列，多列按书写顺序输出。

```sql
SELECT *
FROM "longlist";

SELECT "title"
FROM "longlist";

SELECT "title", "author"
FROM "longlist";
```

三条都返回 78 行，只改变输出列；相同作者不会自动合并。


只想浏览少量记录时，下一步加 **`LIMIT`** 限制返回行数：

```sql
SELECT "title"
FROM "longlist"
LIMIT 10;
```

**没有 `ORDER BY` 就不保证顺序**；`LIMIT 10` 只限制行数，不代表前十名。


## WHERE：筛选行与组合条件

源码：[2-WHERE.sql](../lecture-source/2-WHERE.sql)、[5-compound.sql](../lecture-source/5-compound.sql)。

`LIMIT` 只能少看几行，不能选择“哪几行”。课堂接着用 `WHERE` 先按年份筛选，再引入不等号、逻辑运算符和括号。

只看 2023 年入围书籍，用 **`WHERE`** 保留满足条件的行；筛选列不必出现在输出中。

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" = 2023;
```

返回 13 本书。`WHERE` 只保留条件为真的行，假或 `NULL` 均被排除。


| 运算符 | 含义 |
|---|---|
| `=` | 等于 |
| `!=`、`<>` | 不等于 |
| `<` | 小于 |
| `>` | 大于 |
| `<=` | 小于等于 |
| `>=` | 大于等于 |
| `AND` | 两个条件都为真 |
| `OR` | 至少一个条件为真 |
| `NOT` | 对条件取反 |

查询仅 2022 年或 2023 年入围、且不是精装的书：

```sql
SELECT "title", "year", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

26 本候选书中，排除精装后剩 24 本；仍是书籍明细。

> **注意：`AND` 比 `OR` 优先，混用时加括号。** 去掉括号，装帧条件只约束 2023 年；`OR` 两侧都要写完整比较。

**条件判断同一行**：`"year" = 2022 AND "year" = 2023` 不可能成立。`!= 'hardcover'` 也可写成 `NOT ("format" = 'hardcover')`。


## NULL：判断有没有记录值

源码：[3-NULL.sql](../lecture-source/3-NULL.sql)。

课程查看 `translator` 时发现有些书没有记录译者，于是引入 `NULL`。**`NULL`** 表示缺失、未知或不适用，不等于 `0` 或空字符串 `''`。

- 检查缺失用 **`IS NULL`**
- 检查有值用 **`IS NOT NULL`**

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

这里只能说“未记录译者”，不能断言现实中没有译者。

第二条返回另 76 本书。命令行可能把 `NULL` 显示为空白。

> **注意：`= NULL`、`!= NULL` 都不能判断缺失。** 未知值也不会因取反就变成真，因此 `!= 'hardcover'` 也会排除装帧缺失的行。


## LIKE：按文本模式筛选

源码：[4-LIKE.sql](../lecture-source/4-LIKE.sql)。

等值条件要求知道完整文本。课堂接着演示只知道片段或部分拼写时的模式匹配：用 **`LIKE`**；模式匹配整个文本，表达“包含”需在两侧加 `%`。

| 模式 | 匹配范围 |
|---|---|
| `'%love%'` | 包含 love；`%` 代表零个或多个字符 |
| `'The%'` | The 开头 |
| `'The %'` | The 加空格开头 |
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

第一条查询 `LIKE '%love%'` 返回以下书名：

- Die, My Love
- Love in the Big City
- Love in the New Millennium
- More Than I Love My Life

第二条查询 `LIKE 'P_re'` 返回 `Pyre`。

空格参与匹配。

`'The%'` 也可能匹配 Their，`'%love%'` 不要求 love 是独立单词。

多个通配符可以组合。课堂还演示过：

```sql
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'The%love%';

SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'T____';
```

当前库没有匹配这两个模式的书名；它们分别表示“The 开头且后面某处有 love”和“T 开头、共四个字符”。

SQLite 内置 `LIKE` 默认只对 ASCII 英文字母忽略大小写。


## 范围与日期：写清端点

源码：[6-range.sql](../lecture-source/6-range.sql)、[7-dates.sql](../lecture-source/7-dates.sql)。

年份、评分、页数等条件常不是单点相等，而是一个范围。课堂先把多个 `OR` 年份条件收敛为范围写法，再把同一思路用于日期文本。

**`BETWEEN ... AND ...` 包含两端**，下面覆盖 2019、2020、2021、2022 四个入围年份，等价于 `"year" >= 2019 AND "year" <= 2022`：

```sql
SELECT "title", "year"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

仅 2019 年或 2022 年应写成 `"year" = 2019 OR "year" = 2022`。

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
WHERE "rating" > 4.0 AND "votes" > 10000;
```

上例保留同时达标的书籍，不求平均或总和。`BETWEEN` 不会自动交换上下界。


本表出版日期格式统一，文本顺序与日期先后一致：

```sql
SELECT "title", "published"
FROM "longlist"
WHERE "published" BETWEEN '2019-01-01' AND '2019-12-31'
ORDER BY "published", "title", "isbn";
```

返回 14 行：出版日期为 2019 年 1 月 1 日至 12 月 31 日，含两端；带时间的字段还需考虑结束当天的覆盖。


## ORDER BY：排序后截取

源码：[8-ORDER BY.sql](../lecture-source/8-ORDER%20BY.sql)。

课堂先给“评分前 10”写出 `ORDER BY rating LIMIT 10`，发现默认升序得到的是低分端，再引入 `DESC` 和多列排序。

**`ORDER BY`** 指定先后，`ASC` 升序（默认），`DESC` 降序；

多项从左到右比较，前项相同才比较后项。

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC, "title" ASC, "isbn" ASC
LIMIT 10;
```

返回十本书，前三本为：

| title | rating | votes |
|---|---:|---:|
| The Eighth Life | 4.52 | 16350 |
| A New Name: Septology VI-VII | 4.5 | 479 |
| The Other Name: Septology I-II | 4.19 | 1245 |

**方向分别生效**：`ORDER BY "rating", "votes" DESC` 是评分升序、票数降序。

`LIMIT 10` 可能截断并列，不是前十个不同评分。


## 逐行表达式与 AS：计算每本书的值

官方 [aggregate.sql](../lecture-source/9-aggregate.sql) 把 `ROUND`、`AS` 和聚合函数放在同一阶段。这里先区分两件事：`ROUND(rating, 1)` 仍是一行一个结果，`AVG(rating)` 才把多行收成一个统计值。

**表达式**逐行计算值；`ROUND(数值, 位数)` 四舍五入。

逐本舍入评分，仍保留书籍明细：

```sql
SELECT "title", "rating", ROUND("rating", 1) AS "rounded_rating"
FROM "longlist"
WHERE "year" = 2023
ORDER BY "title", "isbn"
LIMIT 3;
```

| title | rating | rounded_rating |
|---|---:|---:|
| A System So Magnificent It Is Blinding | 3.62 | 3.6 |
| Boulder | 3.77 | 3.8 |
| Is Mother Dead | 3.76 | 3.8 |

**`ROUND` 不合并行**，去掉 `LIMIT` 仍有 13 行。

`AS` 给结果列起别名，不改原表；舍入后的数值不保证固定显示尾随零。

## 聚合：统计一批书

源码：[aggregate.sql](../lecture-source/9-aggregate.sql)。

当问题从“哪些书符合条件”变成“这批书总体如何”，课堂引入聚合函数。要把多行算成统计结果，用**聚合函数**；不分组时，整批输入汇总成一行。

| 函数 | 统计对象 | 没有可统计值时 |
|---|---|---|
| `AVG(列)` | 非空数值的平均值 | `NULL` |
| `MIN(列)` | 非空值中的最小值 | `NULL` |
| `MAX(列)` | 非空值中的最大值 | `NULL` |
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

全表平均约 `3.7537`；第二条先选出 2023 年的 13 本书，再求平均、舍入，得到一行 `3.79`。

**`WHERE` 决定样本，`LIMIT` 截取结果**；

`AVG` 跳过空值，不按票数自动加权。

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
|---:|---:|---:|---:|---:|
| 78 | 76 | 3.05 | 4.52 | 604173 |

`COUNT("translator")` 数有译者信息的书，不是不同译者人数；

`SUM("votes")` 加票数，`COUNT("votes")` 只数非空记录。

`MIN` / `MAX` 也可用于文本，但比较的是排序值：`MAX(title)` 得到字母序靠后的标题，不是最长标题；`MIN(title)` 得到字母序靠前的标题，不是最短标题。


### 最高值与最高记录

**最高值**：要最高评分用 `MAX`；

**最高记录**：要一本最高评分书的明细，排序取一行：

```sql
SELECT MAX("rating") AS "highest_rating"
FROM "longlist";

SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC, "title" ASC, "isbn" ASC
LIMIT 1;
```

第一条返回最高评分 `4.52`；

第二条返回一本最高评分书的明细：

| title | rating | votes |
|---|---:|---:|
| The Eighth Life | 4.52 | 16350 |

**并列时 `LIMIT 1` 只取一本**；

## DISTINCT：明确去重对象

课堂在统计出版社数量时发现 `COUNT(publisher)` 会把同一出版社重复计入，于是在 [aggregate.sql](../lecture-source/9-aggregate.sql) 中引入 `COUNT(DISTINCT publisher)`。这里同时看 `SELECT DISTINCT` 的整行去重。

**`DISTINCT`** 对选出的整行结果去重；列不同，比较对象也不同：

```sql
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

得到 33 个出版社、60 个“年份、出版社”组合。

同一出版社在不同年份仍是不同组合。去重不统计各出版社的书数。

要数不同出版社，把 `DISTINCT` 放到 `COUNT` 内部：

```sql
SELECT COUNT(*) AS "book_records",
       COUNT("publisher") AS "publisher_values",
       COUNT(DISTINCT "publisher") AS "publishers"
FROM "longlist";
```

| book_records | publisher_values | publishers |
|---:|---:|---:|
| 78 | 78 | 33 |

依次是记录数、非空值数、不同非空值数。

`SELECT DISTINCT COUNT("publisher") FROM "longlist";` 仍得 `78`，因为先计数，再对统计结果去重。

`SELECT DISTINCT` 把多个 `NULL` 合为一行；`COUNT(DISTINCT 列)` 不计 `NULL`。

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

**明细结果**

| title | rating | votes |
|---|---:|---:|
| Still Born | 4.14 | 7647 |
| Time Shelter | 4.05 | 3142 |
| Pyre | 4.04 | 1302 |

**统计结果**

| books | average_rating | total_votes |
|---:|---:|---:|
| 3 | 4.08 | 12091 |

**同样的条件，明细保留三本书，聚合汇总成一行。** `> 4.0` 不含恰好 4.0 分。

第二条无需排序、截取书籍：需求已从“显示哪些书”变为“这批书的统计”。

## 子句书写顺序与逻辑过程

方括号表示可选部分，不是 SQL 字符：

```text
SELECT [DISTINCT] 列或表达式 [AS 别名], ...
FROM 表
[WHERE 条件]
[ORDER BY 排序项]
[LIMIT 行数];
```

逻辑上可读成：

```text
来源 → 筛选行 → 逐行计算或整体聚合 → 结果去重 → 排序、截取
```

**这是理解语义的顺序，不是实际执行步骤**。

聚合值不能直接放在 `WHERE` 中筛选。函数内部的 `DISTINCT` 处理该函数的输入。

## 复习自测

1. 为什么先确认“结果中一行代表什么”，再决定用逐行表达式还是聚合？
2. `SELECT`、`WHERE`、`ORDER BY`、`LIMIT` 分别改变列、输入行、顺序和结果行数中的哪一个？
3. 为什么 `translator IS NULL` 和 `translator = NULL` 不是同一种判断？
4. `LIKE '%love%'`、`LIKE 'The%'`、`LIKE 'The %'`、`LIKE 'P_re'` 的匹配范围有什么差别？
5. `BETWEEN 2019 AND 2022` 包含哪些年份？如果只要 2019 和 2022 应该怎么改逻辑？
6. 没有 `ORDER BY` 时，`LIMIT 10` 为什么不能读作“前十名”？
7. `ROUND(rating, 1)` 和 `ROUND(AVG(rating), 2)` 的输入行有什么不同？
8. `COUNT(*)`、`COUNT(translator)`、`COUNT(DISTINCT publisher)` 分别统计什么？
9. `SELECT DISTINCT year, publisher` 的一行是什么？“年份、出版社组合”去重和只按出版社去重有什么不同？
10. 打开课堂源码后，如何只用 `.schema` 和一条查询确认本周 `longlist` 是单表版？
11. SQL 标准与 SQLite、MySQL、PostgreSQL 的方言之间是什么关系？
12. `MAX(title)` 为什么不是最长标题？

## 官方资料与许可

本文依据 CS50 / Harvard University 官方课程资料进行中文整理，复用部分查询示例和插图；SQLite 文档用于核对语义。本文保留官方主线和课堂源码路径，压缩历史背景、课程环境和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 署名与许可：课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL · Week 0 官方视频](https://cs50.harvard.edu/sql/weeks/0/)
- [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
- [SQLite · SQL Keywords](https://www.sqlite.org/lang_keywords.html)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · SQL Language Expressions](https://www.sqlite.org/lang_expr.html)
- [SQLite · Datatypes：文本比较规则](https://www.sqlite.org/datatype3.html#collating_sequences)
- [SQLite · Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)
- [SQLite · Built-in Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html)
- [SQLite · Command Line Shell](https://www.sqlite.org/cli.html)
- [SQLite · Date And Time Functions](https://www.sqlite.org/lang_datefunc.html)
