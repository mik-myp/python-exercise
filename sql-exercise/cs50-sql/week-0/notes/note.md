# Week 0 · Querying（查询）复习讲义

这份讲义用于看完 Week 0 视频后的复盘。主线是：把“我要什么数据”翻译成 `SELECT`、`WHERE`、`ORDER BY`、`LIMIT`、逐行表达式、聚合和去重。

Week 0 使用单表版 `longlist`：一行是一本书，一列是书的一个属性。`title`、`author`、`translator`、`publisher`、`format`、`published`、`year`、`pages`、`rating`、`votes` 等字段共同描述这本书；`translator` 可能缺失。`published` 以 `YYYY-MM-DD` 文本保存，统一格式时可按范围比较。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

## 课堂主线

### 1. 数据库、SQL 与一行

数据库是组织数据并支持创建、读取、更新、删除的体系；DBMS 是操作数据库的软件。SQL 是与数据库交互的语言。SQLite、MySQL、PostgreSQL 都支持 SQL，但具体行为和方言细节仍要按所用 DBMS 核对。

开始查询前，先确定结果中的一行代表什么：

| 想要的结果 | 一行是什么 | 常用操作 |
|---|---|---|
| 符合条件的书籍明细 | 一本书 | 选列、筛选、排序 |
| 每本书舍入后的评分 | 一本书 | 逐行表达式 |
| 一批书的平均分、总票数 | 整批数据的一个统计值 | 聚合 |
| 不重复的出版社名称 | 一家出版社 | `DISTINCT` |

有数字不等于要聚合：每本书的评分是明细；所有书的平均评分才是统计。

### 2. 选列与 `LIMIT`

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

`WHERE` 保留满足条件的输入行。多个条件混合时优先写括号：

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

`translator = NULL` 不会找出缺失值；判断缺失必须用 `IS NULL` 或 `IS NOT NULL`。

`LIKE` 用模式描述文本。`%` 匹配零个或多个字符，`_` 匹配恰好一个字符：

```sql
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';
```

`The%` 也会匹配 `Their`；要限定单词 `The` 后接空格，应写 `The %`。SQLite 默认对 `LIKE` 中的 ASCII 字母不区分大小写，但 `=` 比较区分；迁移 DBMS 时要重新核对大小写规则。

范围有两种常见写法：

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

SELECT "title", "author"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

`BETWEEN` 两端都包含。日期文本使用同样规则时，必须先确认格式一致，否则字典序不一定等于业务时间顺序。

### 4. 排序与截取

`ORDER BY` 决定结果顺序，`LIMIT` 在顺序确定后截取行数：

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

默认是升序 `ASC`，`DESC` 表示降序。多列排序先按第一列；值相同再按后续列。若要结果稳定，可最后补充唯一排序键，例如 `isbn`。

### 5. 逐行表达式与 `AS`

`ROUND` 可以对每一行的评分做计算，`AS` 给输出列命名：

```sql
SELECT "title",
       ROUND("rating", 1) AS "rounded_rating"
FROM "longlist";
```

`ROUND(rating, 1)` 的输入是一行中的一个评分；`ROUND(AVG(rating), 2)` 的输入是一批书聚合后的平均分。两者不是同一种操作。

### 6. 聚合与去重

`AVG`、`MIN`、`MAX`、`SUM`、`COUNT` 把多行输入收拢成一个输出值：

```sql
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "translator_values",
       COUNT(DISTINCT "publisher") AS "publishers",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

`COUNT(*)` 数行；`COUNT(column)` 数该列的非空值；`COUNT(DISTINCT column)` 数不同非空值。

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

`MAX(rating)` 返回最高评分这个值，不是拥有最高评分的那本书。要取记录，应排序后 `LIMIT`；并列时必须定义并列规则。

### 7. 子句顺序与逻辑过程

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

这是理解结果的顺序，不等于数据库实际执行顺序。Week 0 还不能用 `WHERE` 筛选聚合后的结果；这会在 Week 1 的 `HAVING` 中展开。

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
- 结论：数量用 `COUNT(DISTINCT publisher)`；名单用 `SELECT DISTINCT publisher`。

## 来源

- [CS50 SQL · Week 0 官方视频](https://cs50.harvard.edu/sql/weeks/0/)
- [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · 表达式](https://www.sqlite.org/lang_expr.html)
- [SQLite · 聚合函数](https://www.sqlite.org/lang_aggfunc.html)
- [SQLite · 标量函数](https://www.sqlite.org/lang_corefunc.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
