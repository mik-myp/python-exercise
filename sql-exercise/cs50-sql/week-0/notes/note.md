# Week 0 · Querying（查询）复习讲义

最近更新：2026-11-17

这份讲义从单表查询开始，不要求数据库前置。顺读时先确定“一行是什么”，再学选列、筛行、排序，最后区分逐行计算与整体汇总。回查题目结构可直接到[方法选择速查](#方法选择速查)。

本页查询使用 SQLite 的课堂 `longlist.db`；新检出先按[课堂源码说明](../lecture-source/README.md)获取该库，以只读方式打开即可。

Week 0 使用单表版 `longlist`：一行是一本书，一列是书的一个属性。数据来源由课程整理，主要结合 Booker Prize 入围名单与 Goodreads 评分等信息；查询时仍以数据库实际字段和值为准。`title`、`author`、`translator`、`publisher`、`format`、`published`、`year`、`pages`、`rating`、`votes` 等字段共同描述这本书；`translator` 可能缺失。`published` 以 `YYYY-MM-DD` 文本保存，统一格式时可按范围比较。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

## 课堂主线

### 1. 数据库、SQL 与一行

数据库是组织数据并支持创建、读取、更新、删除的体系；DBMS 是操作数据库的软件。SQL 是与数据库交互的语言。SQL 有 ANSI / ISO 标准，但各 DBMS 通常只实现一个子集并加入方言；SQLite、MySQL、PostgreSQL 都支持 SQL，具体行为和语法仍要按所用 DBMS 核对。

SQLite 是嵌入应用的数据库引擎，本课程先用它查询本地数据库文件。后面遇到 MySQL、PostgreSQL 时，查询思路可以复用，连接方式和部分语法需要重新核对。

进入 SQLite 后先会几个点命令：`.help` 查帮助，`.quit` 退出，`.tables` 列出表，`.schema` 查看建表结构；`.headers on` 和 `.mode column` 只改善显示格式，不改变数据。它们是 SQLite CLI 命令，不是 SQL 语句。

开始查询前，先确定结果中的一行代表什么：

| 想要的结果 | 一行是什么 | 常用操作 |
|---|---|---|
| 符合条件的书籍明细 | 一本书 | 选列、筛选、排序 |
| 每本书舍入后的评分 | 一本书 | 逐行表达式 |
| 一批书的平均分、总票数 | 整批数据的一个统计值 | 聚合 |
| 不重复的出版社名称 | 一个不同的名称值 | `DISTINCT` |

有数字不等于要聚合：每本书的评分是明细；所有书的平均评分才是统计。

### 2. 选列与 `LIMIT`

基本语法形态：

```text
SELECT 列或表达式, ...
FROM 表
[LIMIT 行数];
```

`SELECT` 决定输出哪些列，`FROM` 指定来源表：

```sql
SELECT *
FROM "longlist";

SELECT "title", "author"
FROM "longlist";
```

`*` 适合第一次观察结构；长期查询应明确列名。双引号用于 SQL 标识符，单引号表示字符串值。

`LIMIT` 只控制返回行数：

```sql
SELECT "title"
FROM "longlist"
LIMIT 10;
```

没有 `ORDER BY` 时，它不是“前十名”，只是当前返回顺序下的 10 行。

### 3. 筛选、空值、模式与范围

基本语法形态：

```text
SELECT ...
FROM 表
[WHERE 条件];

条件:
列 比较运算符 值
列 IS [NOT] NULL
列 [NOT] LIKE '文本模式'
列 [NOT] BETWEEN 起点 AND 终点
```

`WHERE` 只保留条件为真的输入行。`AND` 比 `OR` 先结合；混用时写上括号，让读者看出你是要放宽年份，还是要放宽整组条件：

```sql
SELECT "title", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

`NULL` 表示值缺失。它不是空字符串，不是 `0`，也不等于另一个 `NULL`：

```sql
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL;
```

普通比较遇到 `NULL` 通常得到“未知”；`WHERE` 会排除条件为假或未知的行。因此 `translator = NULL` 不会找出缺失值，`translator != '某人'` 也不会包含缺失的译者。要判断缺失，用 `IS NULL` 或 `IS NOT NULL`。结果少了时，可以先单独查询缺失值，再去检查其他筛选条件。

`LIKE` 用模式描述文本。`%` 匹配零个或多个字符，`_` 匹配恰好一个字符：

```sql
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';
```

`The%` 也会匹配 `Their`；要限定单词 `The` 后接空格，应写 `The %`。一个模式里可以使用多个通配符，例如 `The%love%` 表示以 `The` 开头且后面出现 `love`。SQLite 默认对 `LIKE` 中的 ASCII 字母不区分大小写；`=` 由列或表达式使用的排序规则决定，本例使用默认的 `BINARY`。迁移 DBMS 时要重新核对。

范围有两种常见写法：

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

SELECT "title", "author"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

`BETWEEN` 两端都包含。比较运算不只能用于整数，也可用于浮点数、统一格式的日期文本等；但先要确认列的实际存储形态和排序规则。不等号除 `!=` 外还可写 `<>`，且 `WHERE NOT "format" = 'hardcover'` 与两者等价。课堂日期示例用 `date()` 生成标准日期文本：

```sql
SELECT "title", "published"
FROM "longlist"
WHERE "published" BETWEEN date('2022-05-01') AND date('2022-08-01');
```

若各行为 `YYYY-MM-DD`，字典序与时间顺序一致；格式混杂时不能直接比较。本讲义与练习中 `YYYY-MM-DD` 文本之间用 `<`、`>`、`BETWEEN` 比较，均以此一致性假设为前提。

### 4. 排序与截取

基本语法形态：

```text
SELECT ...
FROM 表
[ORDER BY 排序列 [ASC | DESC], ...]
[LIMIT 行数];
```

`ORDER BY` 决定结果顺序，`LIMIT` 在顺序确定后截取行数：

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

默认是升序 `ASC`，`DESC` 表示降序。多列排序先按第一列；值相同再按后续列。若要结果稳定，可最后补充唯一排序键，例如 `isbn`。

### 5. 逐行表达式与 `AS`

基本语法形态：

```text
SELECT 表达式 AS 输出列名, ...
FROM 表;
```

`ROUND` 可以对每一行的评分做计算，`AS` 给输出列命名：

```sql
SELECT "title",
       ROUND("rating", 1) AS "rounded_rating"
FROM "longlist";
```

`ROUND(rating, 1)` 的输入是一行中的一个评分；`ROUND(AVG(rating), 2)` 的输入是一批书聚合后的平均分。两者不是同一种操作。`AS` 只给本次输出命名，不改表字段；不要依赖数据库特有的 `WHERE` 别名支持，按原列表达式写条件更清楚。

### 6. 聚合与去重

聚合与去重的基本形态：

```text
SELECT 聚合函数(列), ...
FROM 表;

SELECT DISTINCT 列, ...
FROM 表;
```

先只观察一个聚合：

```sql
SELECT AVG("rating") AS "average_rating"
FROM "longlist";
```

这里不再一行一本书，而是整批图书的评分合成一个平均值。先加 `WHERE` 就会缩小参与计算的图书范围。掌握这个变化后，再组合多个统计：

```sql
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "translator_values",
       COUNT(DISTINCT "publisher") AS "publishers",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

`AVG` 求均值，`SUM` 求总和，`MIN` / `MAX` 求最小 / 最大值，它们忽略输入中的 `NULL`。`COUNT(*)` 数行；`COUNT(column)` 数该列非空值；`COUNT(DISTINCT column)` 数不同非空值。

如果筛选后没有输入行，本节这种不分组聚合仍返回一行：`COUNT` 是 `0`，`AVG` / `MIN` / `MAX` / `SUM` 是 `NULL`。所以“没有符合条件的书”和“平均分为 0”是不同结果。

`SELECT DISTINCT` 对选出的整行去重：

```sql
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

第二例的一行是“年份 + 出版社”组合；同一出版社在不同年份仍是不同结果。`DISTINCT` 输出唯一组合，但不统计组数。

`MAX(rating)` 返回最高评分这个值，不是拥有最高评分的那本书。只要一条最高分记录，可排序后 `LIMIT 1`，并用后续排序键决定并列时选谁；要求保留所有并列最高者时，不能用 `LIMIT 1` 代替。`MAX` / `MIN` 也可用于文本，按排序规则取“最后 / 最前”，不是取最长标题。

### 7. 子句书写顺序

书写顺序：

```text
SELECT [DISTINCT] → FROM → WHERE → ORDER BY → LIMIT
```

理解和检查结果时，常按逻辑阅读顺序推一遍：

```text
FROM → WHERE → SELECT / DISTINCT → ORDER BY → LIMIT
```

逻辑阅读顺序帮助解释语义，不等于数据库实际执行顺序。聚合函数把多行收拢成一个值，因此不能用 Week 0 的 `WHERE` 筛选聚合后的结果；`HAVING` 会在 Week 1 展开。

## 方法选择速查

### 1. 先读题四问

```text
输出一行：
输出哪些列：
哪些行要保留：
要不要排序或截取：
```

### 2. 选择主结构

```text
A. 决定输出列 → SELECT
B. 决定哪些输入行保留 → WHERE
   ├─ 值缺失 → IS NULL / IS NOT NULL
   ├─ 文本模式 → LIKE
   ├─ 范围 → 比较运算符或 BETWEEN
   └─ 多条件 → AND / OR + 括号

C. 决定结果顺序 → ORDER BY
   └─ 只要前几名 → 先 ORDER BY，再 LIMIT

D. 一行内计算 → 表达式 + AS
E. 多行收拢成一个统计值 → AVG / MIN / MAX / SUM / COUNT
F. 输出唯一组合 → SELECT DISTINCT
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| `LIMIT` vs 前几名 | 没有明确排序时，`LIMIT` 只截取行数，不表示排名 |
| `= NULL` vs `IS NULL` | 判断值缺失用 `IS NULL`；普通比较不会匹配 `NULL` |
| `The%` vs `The %` | 前者匹配任意 `The` 开头文本；后者要求 `The` 后有明确空格 |
| `BETWEEN` vs排除端点 | `BETWEEN` 两端都包含；排除端点用 `<`、`>` |
| 逐行表达式 vs 聚合 | 输出一行一本书用表达式；整批数据输出一个统计值用聚合 |
| `COUNT(*)` vs `COUNT(column)` | 前者数行；后者只数该列非空值 |
| `DISTINCT` vs `COUNT(DISTINCT)` | 前者输出唯一行；后者输出不同非空值的数量 |
| `MAX(rating)` vs找最高分图书 | 前者返回值；后者要排序取记录，并处理并列 |

### 4. 两个完整决策样例

#### 样例 1：找评分最高的前 10 本书，评分相同时票数多者在前

- 读题：一行是一本书；输出书名、评分、票数；只取排序后的 10 行。
- 推理：先按评分降序，再按票数降序，最后截取 10 行。
- 结论：`ORDER BY` 两个排序键加 `LIMIT`。若要结果稳定，可再补充唯一排序键。

#### 样例 2：统计有几家出版社，并列出这些出版社

- 读题：一个结果要数量，一个结果要名单；两个结果的一行不同。
- 推理：数量是不同非空出版社的个数；名单是唯一出版社值。
- 结论：数量用 `COUNT(DISTINCT publisher)`；名单先排除 `publisher IS NULL`，再用 `SELECT DISTINCT publisher`。否则名单可能多一行空值，两份结果的统计口径不一致。

## 来源

- [CS50 SQL · Week 0 官方视频](https://cs50.harvard.edu/sql/weeks/0/)
- [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · CLI](https://www.sqlite.org/cli.html)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · 表达式](https://www.sqlite.org/lang_expr.html)
- [SQLite · 聚合函数](https://www.sqlite.org/lang_aggfunc.html)
- [SQLite · 标量函数](https://www.sqlite.org/lang_corefunc.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
