# Week 0 · Querying（查询）

最近更新：2026-11-23

单表查询的核心只有一件事：先定清**结果里的一行代表什么**，再组合选列、筛选、排序与汇总。做题回查可直接跳到 [方法选择速查](#方法选择速查)。

> **课堂库准备**：本页示例使用 SQLite 单表版 `longlist.db`（新检出先按 [课堂源码说明](../lecture-source/README.md) 获取，只读打开即可）。

单表 `longlist` 中，**一行是一本书**，常用字段按用途分三组：

- **书目信息**：`title`、`author`、`translator`（可能为 `NULL`）、`publisher`
- **出版与篇幅**：`format`、`published`（`YYYY-MM-DD` 文本）、`year`、`pages`
- **读者反馈**：`rating`、`votes`

<a href="images/book-table.jpg"><img src="images/book-table.jpg" alt="图书表中每行记录一本书，title 和 author 列分别记录书名和作者" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

---

## 1. 数据库、SQL 与一行

数据库按结构存储数据并支持增删改查，DBMS 负责解析语句与读写数据。SQL 有 ANSI / ISO 标准，但 SQLite、MySQL、PostgreSQL 各自带有方言——**查询思路通用，具体语法和边界按当前 DBMS 核对**。

进入 SQLite 终端后，先分清**点命令**和 **SQL**：

- **点命令**（由 SQLite CLI 自己处理，不是 SQL）：`.help` 查帮助、`.quit` 退出、`.tables` 列所有表、`.schema` 看建表结构；`.headers on` 和 `.mode column` 只改终端显示，不改数据。
- **SQL 语句**：以分号 `;` 结尾，交给数据库引擎查询或修改数据。

写查询前，先确认**输出的一行代表什么**：

| 想要的结果 | 一行是什么 | 常用操作 |
|---|---|---|
| 符合条件的书籍明细 | 一本书 | 选列、筛选、排序 |
| 每本书舍入后的评分 | 一本书 | 逐行表达式 |
| 一批书的平均分、总票数 | 整批数据的一个统计值 | 聚合函数 |
| 不重复的出版社名称 | 一个不同的名称值 | `DISTINCT` |

> **粒度提醒**：有数字不等于要聚合。每本书的评分仍属于那一行；只有把多本书合成一个统计值时，结果才从“明细”变成“汇总”。

---

## 2. 选列与 `LIMIT`

`SELECT` 决定输出哪些列，`FROM` 指定数据来源表，`LIMIT` 只截取前 N 行：

```sql
-- 观察表结构时可用 * 取出全部列；正式查询应明确列名，避免表结构变动扩大输出
SELECT * FROM "longlist";

-- SQL 中双引号包标识符（表名/列名），单引号包字符串值
SELECT "title", "author"
FROM "longlist";

-- 仅截取 10 行，不保证任何业务顺序
SELECT "title"
FROM "longlist"
LIMIT 10;
```

**核心坑点**：没有 `ORDER BY` 时，`LIMIT 10` 只是“任意 10 行”，绝不是“前十名”。要取排名，必须先排序再截取。

---

## 3. 筛选、空值、模式与范围

`WHERE` 逐行判断条件，只保留结果为**真**的行（结果为**假**或**未知**都会被丢弃）。条件里可以读取未出现在 `SELECT` 中的列。

### 组合条件：`AND` 优先于 `OR`

需求：“2022 或 2023 年出版，且不是精装（`hardcover`）”：

```sql
SELECT "title", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

去掉括号后，`AND` 先结合，语义会变成“2022 年的全部书，或者 2023 年的非精装书”。用假设输入对照一下：

| 假设输入 | 保留括号 | 去掉括号 |
|---|---|---|
| 2022 年，`hardcover` | 排除（装帧不符） | **保留**（2022 已使 `OR` 为真） |
| 2023 年，`hardcover` | 排除 | 排除（2023 分支仍需非精装） |
| 2023 年，`paperback` | 保留 | 保留 |
| 2021 年，`paperback` | 排除 | 排除 |

> **写法习惯**：`AND` 与 `OR` 混用时一律加括号，不赌优先级。不等于还可写 `<>` 或 `NOT "format" = 'hardcover'`。

### 空值 `NULL`：缺失不是“不相等”

`NULL` 表示值缺失，不是空字符串 `''` 或 `0`。普通比较运算符遇上 `NULL` 会得到**未知**，不会被 `WHERE` 保留：

```sql
-- 正确：专门判断缺失
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL;

-- 若想排除某位译者、同时保留“没有译者”的书，必须显式补上 IS NULL
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" != 'Sophie Hughes'
   OR "translator" IS NULL;
```

**核心坑点**：`translator = NULL` 查不到任何缺失行；`translator != '某人'` 只保留“已知译者且不是某人”的行，缺失译者的行会被静默排除。

### 文本模式：`LIKE` 通配符

`LIKE` 按模式匹配文本，核心通配符只有两个：`%`（匹配 0 个或多个字符）和 `_`（匹配恰好 1 个字符）。

```sql
SELECT "title" FROM "longlist" WHERE "title" LIKE '%love%'; -- 包含 love
SELECT "title" FROM "longlist" WHERE "title" LIKE 'The %';  -- 以 "The " 开头（带空格）
SELECT "title" FROM "longlist" WHERE "title" LIKE 'P_re';   -- 4 字符，如 Pyre / Pore
```

**细节与边界**：

- `The%` 会顺带匹配 `Their`；想限定单词 `The` 开头必须留空格写 `'The %'`。通配符也可组合，如 `'The%love%'`。
- SQLite 默认 `LIKE` 对 ASCII 字母**不区分大小写**，而 `=` 按排序规则判断（默认 `BINARY` 区分大小写）；换到其他 DBMS 时需重新核对。

### 范围与日期：`BETWEEN` 与存储格式

闭区间筛选时，下面两种写法等价：

```sql
SELECT "title", "author"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

-- BETWEEN 两端都包含；要排除端点改用 > 或 <
SELECT "title", "author"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

日期也能按范围筛选。课堂源码用 `date()` 生成标准日期文本（`YYYY-MM-DD`）来筛选 2022 年 5 月至 8 月出版的书：

```sql
SELECT "title", "published"
FROM "longlist"
WHERE "published" BETWEEN date('2022-05-01') AND date('2022-08-01');
```

**前提边界**：`YYYY-MM-DD` 按“定宽年-月-日”存储，字典序恰好等于时间顺序，才能直接用 `<`、`>`、`BETWEEN` 比较。如果列里日期格式混杂（如 `2022-5-1` 或 `May 1, 2022`），直接比较会出错。

---

## 4. 排序与截取

`ORDER BY` 先定顺序（默认升序 `ASC`，降序写 `DESC`），`LIMIT` 再截前几条：

```sql
-- 先按评分降序；评分相同，再按票数降序；最后取前 10 本
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

**核心坑点**：多列排序逐级兜底，只有前一列相等才比下一列。如果所有排序列都相同，先后顺序仍不确定；需要结果严格稳定时，可在末尾补唯一键（如 `isbn`）。

---

## 5. 逐行表达式与 `AS`

标量函数逐行计算，**不改变结果粒度**；`AS` 给输出列起别名，只影响本次结果表头，不修改原表结构：

```sql
-- ROUND 作用在每一行的 rating 上，输出依然是“一行一本书”
SELECT "title",
       ROUND("rating", 1) AS "rounded_rating"
FROM "longlist";
```

**两个容易混淆的点**：

- `ROUND("rating", 1)` 是**逐行计算**（多少本书就出多少行）；`ROUND(AVG("rating"), 2)` 是先**聚合**出 1 个均值再舍入（整批只出 1 行）。
- 不要依赖方言在 `WHERE` 中引用 `SELECT` 别名，筛选条件直接写原列表达式更稳、也更容易迁移。

---

## 6. 聚合与去重

聚合函数把多行收拢成一个统计值。加 `WHERE` 时，改变的是**参与聚合的样本行**，不是从多个聚合结果里再挑选。

```sql
-- 一次观察常见聚合函数的不同统计口径
SELECT COUNT(*) AS "books",
       COUNT("translator") AS "translator_values",
       COUNT(DISTINCT "publisher") AS "publishers",
       ROUND(AVG("rating"), 2) AS "average_rating",
       SUM("votes") AS "total_votes"
FROM "longlist";
```

同一条 SQL 里，各列统计的单位并不相同：

| 表达式 | 统计对象 | 遇 `NULL` 怎么处理 |
|---|---|---|
| `COUNT(*)` | 所有输入行 | **照常计数** |
| `COUNT("translator")` | 该列非空的行 | 忽略 `NULL` |
| `COUNT(DISTINCT "publisher")` | 不同的非空出版社名 | 忽略 `NULL` |
| `AVG` / `SUM` / `MIN` / `MAX` | 该列非空值 | 忽略 `NULL` |

### 聚合遇空输入会返回什么？

如果 `WHERE` 筛完后只剩 **0 行**，不带 `GROUP BY` 的聚合查询仍会返回 **1 行**：

- `COUNT(...)` 返回 `0`（确实数出了 0 个对象）。
- `AVG` / `MIN` / `MAX` / `SUM` 返回 `NULL`（没有可算的样本，“无符合条件的书”不同于“平均分为 0”）。

### `SELECT DISTINCT`：按整行去重

`DISTINCT` 作用在 `SELECT` 选出的**整列组合**上，只去重、不计数：

```sql
-- 唯一的出版社名单
SELECT DISTINCT "publisher"
FROM "longlist"
ORDER BY "publisher";

-- 唯一的“年份 + 出版社”组合（同一出版社在不同年份算不同行）
SELECT DISTINCT "year", "publisher"
FROM "longlist"
ORDER BY "year", "publisher";
```

### `MAX` / `MIN` 的两个常见误用

- **只返极值，不带所属行**：`MAX("rating")` 只给最高分，不会自动带出书名。只要 1 条记录可 `ORDER BY ... DESC LIMIT 1`（并列时靠后续排序键决定）；要保留**所有并列最高分**则不能用 `LIMIT 1`（见 Week 1 子查询）。
- **文本也能取 `MAX` / `MIN`**：按字母/排序规则取“最后 / 最前”，**不是**取最长或最短的标题。

---

## 7. 子句书写与阅读顺序

写 SQL 必须遵守固定语法顺序：

```text
SELECT [DISTINCT] → FROM → WHERE → ORDER BY → LIMIT
```

推导查询结果时，按**逻辑阅读顺序**走一遍最直观（仅用于理解语义，不代表引擎实际执行计划）：

```text
FROM → WHERE → SELECT / DISTINCT → ORDER BY → LIMIT
```

这也解释了为什么 **`WHERE` 里不能直接筛聚合结果**：`WHERE` 处理的是原始输入行，此时聚合值还没算出来。对分组聚合后的结果做筛选，要等 Week 1 的 `HAVING`。

---

## 方法选择速查

### 读题四问

```text
输出一行是什么？  → 明细（一本书）还是统计值（一行汇总）
输出哪些列？      → SELECT / 表达式 / DISTINCT
保留哪些行？      → WHERE（空值 / 模糊匹配 / 区间 / 组合）
要不要排序截取？  → ORDER BY + LIMIT
```

### 主结构选择

```text
A. 选输出列          → SELECT
B. 筛选输入行        → WHERE
   ├─ 值缺失         → IS NULL / IS NOT NULL
   ├─ 文本模式       → LIKE（% / _）
   ├─ 闭区间范围     → BETWEEN 或 >= AND <=
   └─ 组合条件       → AND / OR + 括号
C. 排序与前几名      → 先 ORDER BY，再 LIMIT
D. 逐行加工          → 标量表达式 + AS
E. 多行汇总成一个值  → COUNT / AVG / SUM / MIN / MAX
F. 输出唯一组合      → SELECT DISTINCT
```

### 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| `LIMIT` vs 前几名 | 没有 `ORDER BY` 时，`LIMIT` 只截任意 N 行，不代表排名 |
| `= NULL` vs `IS NULL` | 判缺失必须用 `IS NULL`；普通比较遇 `NULL` 为未知 |
| `The%` vs `The %` | 前者会匹配 `Their`；后者要求 `The` 后紧跟空格 |
| `BETWEEN` vs 排除端点 | `BETWEEN` 两端都包含；排除端点用 `<`、`>` |
| 逐行表达式 vs 聚合 | 保留“一行一本书”用表达式；整批合成 1 个统计值用聚合 |
| `COUNT(*)` vs `COUNT(col)` | 前者数所有行；后者只数该列非空值 |
| `DISTINCT` vs `COUNT(DISTINCT)` | 前者输出唯一行（含 `NULL`）；后者数非空不同值的个数 |
| `MAX(rating)` vs 找最高分图书 | 前者只返回分值；后者要排序取行，或处理并列 |

### 决策样例

**样例 1：找评分最高的前 10 本书，同分按票数多者在前**

- 一行是一本书，输出 `title`、`rating`、`votes`，取前 10 条。
- 写法：`ORDER BY "rating" DESC, "votes" DESC LIMIT 10`；需要绝对稳定再补唯一键（如 `isbn`）。

**样例 2：统计有几家出版社，并列出出版社名单**

- 数量和名单粒度不同，分成两条查询。
- 关键口径差异：`COUNT(DISTINCT "publisher")` 自动忽略 `NULL`，但 `SELECT DISTINCT "publisher"` 会把 `NULL` 当作一行输出。列名单独写时先加 `WHERE "publisher" IS NOT NULL`，才能与数量口径一致。

---

## 来源

- [CS50 SQL · Week 0 官方视频](https://cs50.harvard.edu/sql/weeks/0/)
- [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
- [本地课堂源码](../lecture-source/README.md) · [图片来源说明](images/README.md)
- [SQLite · CLI](https://www.sqlite.org/cli.html) · [SELECT](https://www.sqlite.org/lang_select.html) · [表达式](https://www.sqlite.org/lang_expr.html) · [聚合函数](https://www.sqlite.org/lang_aggfunc.html) · [标量函数](https://www.sqlite.org/lang_corefunc.html)

课程材料来自 CS50 / Harvard University，按 [课程许可](https://cs50.harvard.edu/sql/license/) 采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文为中文复习笔记，非官方笔记 1:1 翻译。
