# Week 0 · Querying（查询）复习讲义

最近更新：2026-11-20

一条查询到底应该返回什么？本周从单表查询开始，先确定“一行是什么”，再学习选列、筛行、排序，最后区分逐行计算与整体汇总。回查题目结构可直接到[方法选择速查](#方法选择速查)。

本页查询使用 SQLite 的课堂 `longlist.db`；新检出先按[课堂源码说明](../lecture-source/README.md)获取该库，以只读方式打开即可。

Week 0 使用单表版 `longlist`：一行是一本书，一列是书的一个属性。数据来源由课程整理，主要结合 Booker Prize 入围名单与 Goodreads 评分等信息；查询时仍以数据库实际字段和值为准。

读示例时，先按字段用途找条件：`title`、`author`、`translator`、`publisher` 描述书目，`format`、`published`、`year`、`pages` 描述出版和篇幅，`rating`、`votes` 用于评分与票数。`translator` 可能缺失；`published` 以 `YYYY-MM-DD` 文本保存，只有格式一致时才直接按日期范围比较。

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

## 课堂主线

### 1. 数据库、SQL 与一行

数据库按结构保存数据，并支持创建、读取、更新、删除记录；DBMS 负责解析语句、访问数据和返回结果。SQL 有 ANSI / ISO 标准，但各 DBMS 通常只实现其中一部分并加入方言。SQLite、MySQL、PostgreSQL 都支持 SQL；基本意图可以迁移，具体语法和边界要按当前 DBMS 核对。

SQLite 是嵌入应用的数据库引擎，本课程先用它查询本地数据库文件。后面遇到 MySQL、PostgreSQL 时，查询思路可以复用，连接方式和部分语法需要重新核对。

进入 SQLite 后先会几个点命令：`.help` 查帮助，`.quit` 退出，`.tables` 列出表，`.schema` 查看建表结构；`.headers on` 和 `.mode column` 只改善显示格式，不改变数据。它们由 SQLite CLI 处理，不是 SQL；分清两类命令，才能知道操作是在改显示还是查数据。

开始查询前，先确定结果中的一行代表什么：

| 想要的结果 | 一行是什么 | 常用操作 |
|---|---|---|
| 符合条件的书籍明细 | 一本书 | 选列、筛选、排序 |
| 每本书舍入后的评分 | 一本书 | 逐行表达式 |
| 一批书的平均分、总票数 | 整批数据的一个统计值 | 聚合 |
| 不重复的出版社名称 | 一个不同的名称值 | `DISTINCT` |

有数字不等于要聚合：每本书的评分仍属于该书这一行，只有合成多本书的评分时，结果粒度才变成整批数据。先定粒度，才能选择保留明细还是收拢多行。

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

`*` 把来源表当前的全部列投影到结果中，适合第一次观察结构；长期查询应明确列名，避免表结构变化意外扩大输出。双引号用于 SQL 标识符，单引号表示字符串值。

`LIMIT` 只截取结果行数，不负责决定哪些行更重要：

```sql
SELECT "title"
FROM "longlist"
LIMIT 10;
```

没有 `ORDER BY` 时，数据库没有收到排名依据，因此它不是“前十名”，只是未规定顺序中的 10 行；要表达“前十名”，先排序，再截取。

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

#### 组合条件：括号决定哪部分一起判断

`WHERE` 判断输入行，不决定输出列。下面只输出书名和装帧，条件仍可读取未输出的年份。需求是“2022 或 2023 年，并且不是精装”：

```sql
SELECT "title", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

有括号时，先判断年份是否属于这两年，再要求装帧不是 `hardcover`。去掉括号后，`AND` 比 `OR` 先结合，就变成“2022 年的都要，或者 2023 年且不是精装”。下面只用假设输入推导条件，不代表课堂库中的具体书：

| 假设输入 | 保留括号 | 去掉括号 |
|---|---|---|
| 2022 年，`hardcover` | 排除：不满足装帧条件 | 保留：年份 2022 已使 OR 为真 |
| 2023 年，`hardcover` | 排除 | 排除：2023 分支还需满足装帧条件 |
| 2023 年，`paperback` | 保留 | 保留 |
| 2021 年，`paperback` | 排除 | 排除 |

差别在于装帧条件约束了哪一个年份分支。`WHERE` 只保留条件为真的行；结果为假或未知时都不保留。

#### 空值：缺少信息不等于已知不相等

`NULL` 表示值缺失，不是空字符串或 `0`。不知道译者是谁，与确定译者不是某人，是不同的信息：

```sql
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL;
```

`IS NULL` 专门判断缺失。普通比较遇到 `NULL` 通常为未知，因此 `translator = NULL` 找不到缺失值；`translator != '某人'` 也只保留已知不相等的译者，不会保留缺失值。若还要包含缺失行，应另写 `OR translator IS NULL`，把“已知不相等”和“未知”明确列为两种允许情况。

#### 文本模式：通配符怎样改变匹配范围

`LIKE` 按模式匹配文本，不是完整字符串比较。`%` 匹配零个或多个字符，`_` 匹配恰好一个字符：

```sql
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';
```

`The%` 也会匹配 `Their`；要限定 `The` 后接空格，应写 `The %`。例如 `The%love%` 表示以 `The` 开头且后面出现 `love`。SQLite 默认对 `LIKE` 中的 ASCII 字母不区分大小写；`=` 由排序规则决定，本例使用默认的 `BINARY`，迁移 DBMS 时要重新核对。

#### 范围：先看端点，再看存储格式

下面两种写法在本例中表达同一个闭区间：

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

SELECT "title", "author"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

`BETWEEN` 两端都包含，对应 `>= 起点 AND <= 终点`；若要排除端点，则分别用 `>` 或 `<`。不等于还可写 `<>`，本例的 `NOT "format" = 'hardcover'` 也表达同一条件。

范围比较还要求值的表示可比较。数值、统一格式的日期文本都可用于范围条件，但应先确认存储形态和排序规则。课堂日期示例用 `date()` 生成标准日期文本：

```sql
SELECT "title", "published"
FROM "longlist"
WHERE "published" BETWEEN date('2022-05-01') AND date('2022-08-01');
```

若各行为 `YYYY-MM-DD`，固定宽度的年、月、日顺序使字典序与时间顺序一致；格式混杂时不能直接比较。本讲义与练习中 `YYYY-MM-DD` 文本之间用 `<`、`>`、`BETWEEN` 比较，均以此一致性假设为前提。

### 4. 排序与截取

基本语法形态：

```text
SELECT ...
FROM 表
[ORDER BY 排序列 [ASC | DESC], ...]
[LIMIT 行数];
```

`ORDER BY` 先为结果定义顺序，`LIMIT` 再在这个顺序上截取行数：

```sql
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

默认是升序 `ASC`，`DESC` 表示降序。先比较第一列，只有相同才比较下一列；若所有排序表达式都相同，先后仍未完全规定。若要结果稳定，可最后补充唯一排序键，例如 `isbn`。

### 5. 逐行表达式与 `AS`

基本语法形态：

```text
SELECT 表达式 AS 输出列名, ...
FROM 表;
```

`ROUND` 在每一行上计算评分，`AS` 给计算出的结果列命名：

```sql
SELECT "title",
       ROUND("rating", 1) AS "rounded_rating"
FROM "longlist";
```

`ROUND(rating, 1)` 的输入是一行中的评分，所以结果仍是一行一本书；`ROUND(AVG(rating), 2)` 先把一批评分收拢成平均值，再舍入。`AS` 只给本次输出命名，不改表字段；不要依赖数据库特有的 `WHERE` 别名支持，按原列表达式写条件更清楚。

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

这次 `SELECT` 不再输出每本书的明细，而把全部输入评分合成一个值。若先加 `WHERE`，改变的是参与计算的样本，不是从多个平均值里再挑选。保持这个输入范围，再组合不同统计：

```sql
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "translator_values",
       COUNT(DISTINCT "publisher") AS "publishers",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

同一条查询中的统计不是同一口径，读取时要给每一列说清单位：

| 表达式 | 本例统计的对象 |
|---|---|
| `COUNT(*)` | 输入的图书行 |
| `COUNT(translator)` | 译者字段不为 `NULL` 的图书行 |
| `COUNT(DISTINCT publisher)` | 不同的非空出版社名称 |
| `AVG(rating)` | 非空评分的均值 |
| `SUM(votes)` | 非空票数之和 |

`MIN` / `MAX` 取最小 / 最大值，与 `AVG`、`SUM` 一样忽略输入中的 `NULL`。因此“多少本书”“多少条译者值”“多少个不同名称”不能互换，也不能只因都用了 `COUNT` 就认为分母一样。

如果筛选后没有输入行，本节这种不分组聚合仍返回一行：`COUNT` 是 `0`，`AVG` / `MIN` / `MAX` / `SUM` 是 `NULL`。前者是在数“没有对象”，后者没有可计算的数值，所以“没有符合条件的书”和“平均分为 0”不同。

`SELECT DISTINCT` 对选出的整行去重；它比较的是输出列的组合，不是只看其中某一列：

```sql
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

第二例的一行是“年份 + 出版社”组合；同一出版社在不同年份仍是不同结果。`DISTINCT` 输出唯一组合，但不统计组数。

`MAX(rating)` 只收拢出最高值，不会带回对应书名。只要一条最高分记录，可排序后 `LIMIT 1`，并用后续排序键决定并列时选谁；要求保留所有并列最高者时，不能用 `LIMIT 1` 代替。`MAX` / `MIN` 也可用于文本，按排序规则取“最后 / 最前”，不是取最长标题；要找所属行，需保留明细并另选结构。

### 7. 子句书写顺序

书写顺序：

```text
SELECT [DISTINCT] → FROM → WHERE → ORDER BY → LIMIT
```

理解和检查结果时，常按逻辑阅读顺序推一遍：

```text
FROM → WHERE → SELECT / DISTINCT → ORDER BY → LIMIT
```

逻辑阅读顺序帮助解释输入如何产生输出，不等于数据库实际执行顺序。聚合函数把多行收拢成一个值，因此不能用 Week 0 的 `WHERE` 筛选聚合后的结果；`HAVING` 会在 Week 1 展开。原因是两者筛选对象不同：`WHERE` 面对输入行，聚合结果要之后才存在。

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
- 推理：先按评分降序，再按票数降序；这两个键先确定保留顺序，`LIMIT` 才有“前 10”的含义。
- 结论：`ORDER BY` 两个排序键加 `LIMIT`。若要结果稳定，可再补充唯一排序键。

#### 样例 2：统计有几家出版社，并列出这些出版社

- 读题：一个结果要数量，一个结果要名单；两个结果的一行不同。
- 推理：数量是不同非空出版社的个数；名单是唯一出版社值。`COUNT(DISTINCT ...)` 会忽略 `NULL`，但 `SELECT DISTINCT` 可能把缺失值作为一行输出。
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
