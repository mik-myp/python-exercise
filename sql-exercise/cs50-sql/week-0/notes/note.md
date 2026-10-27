# Week 0 · Querying（查询）

## 本周问题与成果

官方课堂从一张“每行一本书”的表开始：一行是一条记录，一列是一个属性。数据库适合大量数据、频繁更新和按条件查询；SQL 用来创建、读取、更新、删除数据。数据库管理系统（DBMS）是操作数据库的软件，SQLite、MySQL、PostgreSQL 是不同实现；SQL 有标准，但具体语法和行为要按所用 DBMS 核对。

本周只学习其中的读取，也就是查询。复习时应能：

1. 说明结果中的一行代表什么。
2. 用 `SELECT`、`WHERE`、`ORDER BY`、`LIMIT` 分别改变列、输入行、顺序和结果行数。
3. 区分逐行表达式、聚合和去重。
4. 解释 `NULL`、`LIKE`、范围端点和无排序 `LIMIT` 的边界。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图中 `title` 和 `author` 共同描述一本书；[图片来源与许可](images/README.md)。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，各周源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 资料 | 内容 | 使用方式 |
|---|---|---|
| [longlist.db](../lecture-source/longlist.db) | 单表版图书入围名单，78 行 | 只读打开 |
| [0-SELECT.sql](../lecture-source/0-SELECT.sql)～[9-aggregate.sql](../lecture-source/9-aggregate.sql) | 编号课堂演示链 | 按主题逐段观察 |
| `SELECT.sql`、`WHERE.sql` 等无编号文件 | 同主题备用版本 | 不纳入主路线，避免重复 |

```sh
cd sql-exercise/cs50-sql/week-0/lecture-source
sqlite3 -readonly longlist.db
```

```text
.headers on
.mode column
.tables
.schema longlist
```

点命令不加分号，SQL 以分号结束。`-readonly` 防止误改课堂库。

`longlist` 的关键字段：

| 字段 | 含义 |
|---|---|
| `isbn` | 书籍版本编号，本库中不重复 |
| `title` / `author` / `translator` | 书名、作者、译者；译者可能缺失 |
| `publisher` / `format` / `published` | 出版社、装帧、出版日期 |
| `year` | 入围年份 |
| `pages` / `rating` / `votes` | 页数、评分、票数 |

`published` 以 `YYYY-MM-DD` 文本保存；统一格式时可按范围比较，但它不是独立日期类型。

## 课堂检查点

| 检查点 | 源码 | 必须观察到什么 |
|---|---|---|
| 先看数据 | [0-SELECT.sql](../lecture-source/0-SELECT.sql) | `*` 逐步换成一列或多列 |
| 少看几行 | [1-LIMIT.sql](../lecture-source/1-LIMIT.sql) | `LIMIT` 只截取结果行数，不排序 |
| 筛选条件 | [2-WHERE.sql](../lecture-source/2-WHERE.sql) | 条件决定哪些行进入后续处理 |
| 缺失值 | [3-NULL.sql](../lecture-source/3-NULL.sql) | `IS NULL` 与普通比较不同 |
| 文本模式 | [4-LIKE.sql](../lecture-source/4-LIKE.sql) | `%` 与 `_` 的匹配范围 |
| 组合条件 | [5-compound.sql](../lecture-source/5-compound.sql) | `AND`、`OR` 与括号改变优先级 |
| 数值范围 | [6-range.sql](../lecture-source/6-range.sql) | 比较运算符与 `BETWEEN` 的端点 |
| 日期范围 | [7-dates.sql](../lecture-source/7-dates.sql) | 格式一致的日期文本可比较 |
| 排序截取 | [8-ORDER BY.sql](../lecture-source/8-ORDER%20BY.sql) | 先排序，再 `LIMIT` |
| 汇总 | [9-aggregate.sql](../lecture-source/9-aggregate.sql) | 多行输入聚合成一行输出 |

编号文件之间主要是主题顺序，不依赖前一个文件修改数据库。文件中有少量“错误思路 → 正确写法”的对照，先读注释，再判断报错或结果是否为刻意演示。

## 核心概念

### 数据库、SQL 与一行

查询前先确定结果要表达什么：

| 需要的结果 | 选择 |
|---|---|
| 符合条件的书籍明细 | 选列、筛选行 |
| 每本书舍入后的评分 | 逐行表达式 |
| 一批书的平均评分、总票数 | 聚合 |
| 不重复的出版社名称 | 去重 |

**先确定结果中一行代表什么，再选操作。** 有数字不等于要聚合：每本书的评分是明细，所有书的平均分才是统计。

### 选列与 `LIMIT`

`SELECT` 决定输出哪些列，`FROM` 指定来源表：

```sql
SELECT *
FROM "longlist";

SELECT "title", "author"
FROM "longlist";
```

`*` 便于第一次观察结构，但长期查询应明确列名。双引号用于 SQL 标识符，单引号表示字符串值。

`LIMIT` 只控制返回行数：

```sql
SELECT "title"
FROM "longlist"
LIMIT 10;
```

没有 `ORDER BY` 时，它不是“前十名”，只是某一顺序下的前 10 行。

### 筛选、空值、模式与范围

`WHERE` 保留满足条件的输入行。比较运算符、逻辑运算符和括号可以组合：

```sql
SELECT "title", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

`!=`、`<>` 和 `NOT ... =` 可表达不等，但可读性不同。多个 `AND` / `OR` 混用时，优先写括号。

`NULL` 表示值缺失。它不是空字符串、数字 `0`，也不等于另一个 `NULL`：

```sql
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL;
```

`translator = NULL` 不会筛选出缺失值；判断缺失必须用 `IS NULL` / `IS NOT NULL`。

`LIKE` 用模式描述文本。`%` 匹配零个或多个字符，`_` 匹配恰好一个字符：

```sql
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';
```

`The%` 也会匹配 `Their`；要限定单词 `The` 后接空格，应写 `The %`。模式匹配结果依赖大小写归则，迁移 DBMS 时需核对。

范围有两种常见写法：

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

SELECT "title", "author"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

`BETWEEN` 两端都包含。日期文本使用同样规则时，必须统一格式，否则字典序不一定等于业务时间顺序。

### 排序与截取

`ORDER BY` 在 `LIMIT` 前决定结果顺序：

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

默认是升序 `ASC`；`DESC` 表示降序。多列排序先按第一列，值相同再按后续列。若要结果稳定，可最后补充唯一列，例如 `isbn`。

### 逐行表达式与 `AS`

`ROUND` 对每一行的评分做计算；`AS` 给输出列命名：

```sql
SELECT "title",
       ROUND("rating", 1) AS "rounded_rating"
FROM "longlist";
```

`ROUND(rating, 1)` 的输入是一行中的一个评分；`ROUND(AVG(rating), 2)` 的输入是一批书聚合后的平均分。两者不是同一种操作。

### 聚合与去重

`AVG`、`MIN`、`MAX`、`SUM`、`COUNT` 把多行输入收拢成一个输出值：

```sql
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "translator_values",
       COUNT(DISTINCT "publisher") AS "publishers",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

`COUNT(*)` 数行；`COUNT(列)` 数该列的非空值；`COUNT(DISTINCT 列)` 数不同非空值。

`SELECT DISTINCT` 对选出的整行去重：

```sql
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

第二例的一行是“年份 + 出版社”组合；同一出版社在不同年份仍是不同结果。`DISTINCT` 不统计组数。

`MAX(rating)` 返回最高评分，不是拥有最高评分的那本书。要取记录，应排序后 `LIMIT`；并列时必须定义并列规则。

### 子句顺序与逻辑过程

```text
SELECT [DISTINCT] 列或表达式 [AS 别名], ...
FROM 表
[WHERE 条件]
[ORDER BY 排序项]
[LIMIT 行数];
```

逻辑上可读成：

```text
来源 → 筛选行 → 逐行计算或聚合 → 去重 → 排序、截取
```

这是理解结果的顺序，不等于数据库实际执行顺序。聚合值不能直接放到 `WHERE` 中筛选；按聚合结果筛选是后续 Week 1 的 `HAVING`。

## 预期错误与运行提醒

- 本周所有源码都只读，不修改数据库。
- `.tables`、`.schema`、`.headers`、`.mode` 是 SQLite CLI 点命令；不能加分号。
- `NULL` 与 `= NULL` 的差异是课堂和源码中的高频误区。
- `ORDER BY rating LIMIT 1` 默认取最低分；要最高分必须写 `DESC`。
- 并列值会让 `LIMIT 1` 只取其中一本；若业务需要稳定结果，补充排序键。
- 日期是文本时，先检查格式，再使用范围比较。
- 无编号源码文件与编号文件主题重复；主复习以编号链为准。

## 跨周连接

- Week 0 使用单表 `longlist`，便于专注查询语法和结果含义。
- 同一业务信息拆成多表后，Week 1 引入 ER 图、主外键、子查询、连接、集合和分组。
- 聚合函数本周已经出现；`GROUP BY` 和 `HAVING` 在 Week 1 正式展开。
- SQL 标准与 DBMS 方言的差异会在 Week 6 的 MySQL / PostgreSQL 中再次出现。

## 复习自测

### 闭卷问题

1. 为什么先确认“结果中一行代表什么”，再决定用逐行表达式还是聚合？
2. `SELECT`、`WHERE`、`ORDER BY`、`LIMIT` 分别改变列、输入行、顺序和结果行数中的哪一个？
3. 为什么 `translator IS NULL` 和 `translator = NULL` 不是同一种判断？
4. `LIKE '%love%'`、`LIKE 'The%'`、`LIKE 'The %'`、`LIKE 'P_re'` 的匹配范围有什么差别？
5. `BETWEEN 2019 AND 2022` 包含哪些年份？只要 2019 和 2022 时应如何改逻辑？
6. 没有 `ORDER BY` 时，`LIMIT 10` 为什么不能读作“前十名”？
7. `ROUND(rating, 1)` 和 `ROUND(AVG(rating), 2)` 的输入有什么不同？
8. `COUNT(*)`、`COUNT(translator)`、`COUNT(DISTINCT publisher)` 分别统计什么？
9. `SELECT DISTINCT year, publisher` 的一行是什么？
10. `MAX(title)` 为什么不是最长标题？
11. SQL 标准与 SQLite、MySQL、PostgreSQL 的方言之间是什么关系？

### 运行观察题

1. 打开只读课堂库，用 `.schema longlist` 说出所有列的含义，再查询前 5 本书。
2. 分别执行 `ORDER BY rating ASC LIMIT 1` 和 `DESC LIMIT 1`，记录结果并解释方向。
3. 用一个 `SELECT` 对比 `COUNT(*)`、`COUNT(translator)` 和 `COUNT(DISTINCT publisher)`，解释三个数字为何不同。

## 官方资料与许可

本文依据 CS50 / Harvard University 官方课程资料进行中文整理，复用部分查询示例和插图；SQLite 文档用于核对语义。本文保留官方主线和课堂源码路径，压缩历史背景、课程环境和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。
- 署名与许可：课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL · Week 0 官方视频](https://cs50.harvard.edu/sql/weeks/0/)
- [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · SQL Language Expressions](https://www.sqlite.org/lang_expr.html)
- [SQLite · Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)
- [SQLite · Built-in Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html)
- [SQLite · Command Line Shell](https://www.sqlite.org/cli.html)
