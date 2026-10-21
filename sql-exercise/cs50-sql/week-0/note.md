# Week 0 · Querying（查询）

## 数据库、SQL 与 SQLite

数据库用于存储、组织和管理数据。关系型数据库把数据组织成表：**一行是一条记录，一列是记录的一个属性**。例如，书籍表的一行可以记录一本书，列可以记录书名、作者和出版年份。

对数据的基本操作通常称为 CRUD：创建（Create）、读取（Read）、更新（Update）和删除（Delete）。本周学习的是查询，也就是从已有数据中读取所需内容。

数据库管理系统（DBMS）是管理数据库的软件，SQLite、PostgreSQL 和 MySQL 都是常见的关系型数据库管理系统。它们可以提供图形界面或命令行等操作方式。

SQL（Structured Query Language，结构化查询语言）用于与关系型数据库交互。SQL 有标准，但不同数据库支持的语法和具体行为存在差异，不能假定一条语句在所有数据库中都完全相同。

本课程使用 SQLite。它不需要单独运行数据库服务器，通常把一个数据库保存在一个文件中。数据库的结构称为 schema，包括有哪些表、每张表有哪些列等信息。[^course]

## 打开数据库与认识示例表

下载课程提供的 `longlist.db` 后，在文件所在目录打开终端，运行：

```sh
sqlite3 longlist.db
```

进入 SQLite 命令行后，就可以输入 SQL。**SQL 语句以分号结束**；如果没有输入分号，命令行会继续等待后续内容。

本周主要查询 `"longlist"` 表，数据来自国际布克奖入围书籍。后面的示例会使用以下列：

| 列名 | 含义 |
|---|---|
| `"title"` | 书名 |
| `"author"` | 作者 |
| `"translator"` | 译者 |
| `"publisher"` | 出版社 |
| `"year"` | 入围年份 |
| `"format"` | 装帧形式，如 `'hardcover'`（精装） |
| `"pages"` | 页数 |
| `"rating"` | 评分 |
| `"votes"` | 评分票数 |

例如，`"year" = 2023` 筛选的是 2023 年入围的书，不能直接理解为 2023 年出版的书。[^course]

## SQL 中的名字和值

查询中要区分标识符和具体的值。标识符是表名、列名等对象的名字；值是用来比较或返回的数据。

| 内容 | 本笔记的写法 | 示例 |
|---|---|---|
| 表名、列名、别名 | 双引号 | `"longlist"`、`"title"` |
| 字符串 | 单引号 | `'hardcover'`、`'Love'` |
| 数字 | 不加引号 | `2023`、`4.0` |
| SQL 关键字、函数名 | 大写 | `SELECT`、`COUNT` |

`"title"` 表示名为 title 的列；`'title'` 表示文本 title。**列名和字符串不能混用。**

SQLite 的关键字不区分大小写，因此 `SELECT` 和 `select` 都能使用；统一大写是为了便于阅读。字符串比较是否区分大小写，要看具体运算和比较规则。[^keywords][^expressions]

## SELECT 与 FROM：选择列和来源表

**`SELECT`** 指定结果中要返回的列或表达式，**`FROM`** 指定查询的数据来源。

```sql
-- 查看全部列
SELECT *
FROM "longlist";

-- 只查看书名
SELECT "title"
FROM "longlist";

-- 查看书名和作者
SELECT "title", "author"
FROM "longlist";
```

`*` 表示表中的全部列。选择多个列时用逗号分隔，查询结果的列按 `SELECT` 中的书写顺序显示。

只选择部分列会减少结果中的列数，不会因此减少行数；重复值也会照常返回。`SELECT` 后面还可以写计算表达式，后面的聚合函数就属于这类用法。[^select]

## LIMIT：限制返回行数

**`LIMIT`** 设置查询最多返回多少行，适合先查看少量数据。

```sql
-- 最多查看 10 行书名
SELECT "title"
FROM "longlist"
LIMIT 10;
```

结果只包含 `"title"` 一列，最多有 10 行；如果符合条件的行不足 10 行，就全部返回。

**没有 `ORDER BY` 时，返回顺序没有保证。** 因此，这条语句不能表示“评分最高的 10 本书”；要取前几名，需要先指定排序规则。[^select]

## WHERE：筛选行

**`WHERE`** 对来源数据的每一行判断条件，只保留条件为真的行。条件为假或结果为 `NULL` 的行不会进入结果。

```sql
-- 查看 2023 年入围书籍的书名和作者
SELECT "title", "author"
FROM "longlist"
WHERE "year" = 2023;
```

`WHERE` 决定保留哪些行，`SELECT` 决定这些行显示哪些列。因此，筛选时使用的 `"year"` 不必出现在返回的列中。[^select]

### 比较运算符

比较运算符用来判断两个值之间的关系。

| 运算符 | 含义 |
|---|---|
| `=` | 等于 |
| `!=`、`<>` | 不等于，两种写法在 SQLite 中等价 |
| `<` | 小于 |
| `>` | 大于 |
| `<=` | 小于等于 |
| `>=` | 大于等于 |

```sql
-- 查看精装书
SELECT "title", "format"
FROM "longlist"
WHERE "format" = 'hardcover';

-- 查看装帧形式不为 hardcover 的书
SELECT "title", "format"
FROM "longlist"
WHERE "format" != 'hardcover';
```

SQLite 在未指定其他文本比较规则时，`=` 默认区分大小写，例如 `'Love'` 与 `'love'` 不相等。`!=` 也不会选出值为 `NULL` 的行，空值需要专门判断。[^expressions][^datatype]

### AND、OR 与 NOT

**`AND`**、**`OR`** 和 **`NOT`** 用来组合或否定条件。

| 运算符 | 作用 |
|---|---|
| `AND` | 两个条件都为真时，结果才为真 |
| `OR` | 至少一个条件为真时，结果就为真 |
| `NOT` | 将真变成假、假变成真；对 `NULL` 取反仍为 `NULL` |

```sql
-- 同时满足年份和装帧要求
SELECT "title", "format"
FROM "longlist"
WHERE "year" = 2023 AND "format" = 'hardcover';

-- 2022 年或 2023 年入围的书
SELECT "title", "year"
FROM "longlist"
WHERE "year" = 2022 OR "year" = 2023;

-- 否定“装帧形式为 hardcover”这个条件
SELECT "title", "format"
FROM "longlist"
WHERE NOT ("format" = 'hardcover');

-- 先满足两个年份之一，再排除 hardcover
SELECT "title", "year", "format"
FROM "longlist"
WHERE ("year" = 2022 OR "year" = 2023)
  AND "format" != 'hardcover';
```

**`AND` 的优先级高于 `OR`；混合使用时，用括号写清条件的组合方式。**

同一行的 `"year"` 不可能同时等于 2022 和 2023，因此不能用 `"year" = 2022 AND "year" = 2023` 表达“这两年之一”。`OR` 两侧也要各自写出完整比较条件，不能简写成 `"year" = 2022 OR 2023`。[^expressions]

### IN：匹配列表中的值

**`IN`** 判断一个值是否等于列表中的某个值。对同一列的多个等值条件，它可以让一串 `OR` 更简洁；`NOT IN` 则判断该值是否不在列表中。

```sql
-- 与 year = 2022 OR year = 2023 等价
SELECT "title", "year"
FROM "longlist"
WHERE "year" IN (2022, 2023);

-- 排除这两个年份
SELECT "title", "year"
FROM "longlist"
WHERE "year" NOT IN (2022, 2023);
```

**`NOT IN` 的列表如果含有 `NULL`，未匹配的值也可能得到未知结果而被过滤。** 例如，2021 虽然不等于 2022，但 `2021 NOT IN (2022, NULL)` 的结果仍是 `NULL`。[^expressions]

## NULL：判断缺失值

**`NULL`** 表示没有值，可能是未知、尚未记录或不适用。它不同于数字 `0`，也不同于空字符串 `''`。

普通比较运算遇到 `NULL` 时，结果通常也是 `NULL`，表示未知。因此，`"translator" = NULL` 和 `"translator" != NULL` 都不能用于找出译者缺失的行。

**`IS NULL`** 判断值是否为空，**`IS NOT NULL`** 判断值是否非空。

```sql
-- 译者信息缺失
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NULL;

-- 译者信息已填写
SELECT "title", "translator"
FROM "longlist"
WHERE "translator" IS NOT NULL;
```

即使是 `NULL = NULL`，结果也不是“真”。在 `WHERE` 中，只有为真的条件才会保留行，所以判断缺失值要使用上述专门写法。[^expressions]

## LIKE：按文本模式匹配

**`LIKE`** 判断文本是否符合指定模式。模式匹配的是整个文本；想表达“包含某段文字”，需要在两侧加 `%`。

| 通配符 | 含义 |
|---|---|
| `%` | 任意数量的字符，可以是零个 |
| `_` | 恰好一个字符 |

```sql
-- 标题中包含 love
SELECT "title"
FROM "longlist"
WHERE "title" LIKE '%love%';

-- 标题以 The 开头，Their、They 等开头也符合这个模式
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'The%';

-- 标题以 The 加一个空格开头
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'The %';

-- 标题共 4 个字符，以 P 开头、re 结尾，中间恰好一个字符
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'P_re';

-- 标题以 The 开头，后面还包含 love
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'The%love%';

-- 标题共 5 个字符，以 T 开头
SELECT "title"
FROM "longlist"
WHERE "title" LIKE 'T____';
```

`'P_re'` 可以匹配 `Pyre`、`Pire` 等形式，但这些例子只是说明模式，不表示数据库一定包含这些标题。空格也属于模式的一部分，所以 `'The%'` 和 `'The %'` 的范围不同。

**SQLite 内置的 `LIKE` 默认只对 ASCII 范围内的英文字母忽略大小写。** 例如，`'Love' LIKE '%love%'` 为真；但不能由此推断所有 Unicode 字符都不区分大小写，例如 `'æ' LIKE 'Æ'` 默认不匹配。[^expressions]

## 范围比较与 BETWEEN

比较运算符也可以筛选数值范围。多个范围要求可以用 `AND` 组合。

**`BETWEEN ... AND ...`** 判断值是否处于闭区间，包含左右两个端点。

```sql
-- 页数少于 300，不包含恰好 300 页
SELECT "title", "pages"
FROM "longlist"
WHERE "pages" < 300;

-- 评分大于 4.0，而且票数大于 10000
SELECT "title", "rating", "votes"
FROM "longlist"
WHERE "rating" > 4.0 AND "votes" > 10000;

-- 2019 至 2022 年入围，包含这两个端点
SELECT "title", "year"
FROM "longlist"
WHERE "year" >= 2019 AND "year" <= 2022;

-- 与上一条查询等价
SELECT "title", "year"
FROM "longlist"
WHERE "year" BETWEEN 2019 AND 2022;
```

`BETWEEN` 中的 `AND` 连接的是区间端点。写数值区间时，前面放较小值、后面放较大值，SQLite 不会自动交换它们。待比较的值为 `NULL` 时，上述范围条件不会保留该行。[^expressions]

## ORDER BY：排序

**`ORDER BY`** 指定结果的排序规则。**`ASC`** 表示升序，是默认方向；**`DESC`** 表示降序。

数值升序是从小到大。文本的排序取决于文本比较规则，不能一概理解为中文拼音或不区分大小写的字母顺序。

```sql
-- 按评分升序排列
SELECT "title", "rating"
FROM "longlist"
ORDER BY "rating";

-- 显式写出 ASC，与上一条相同
SELECT "title", "rating"
FROM "longlist"
ORDER BY "rating" ASC;

-- 按评分降序排列
SELECT "title", "rating"
FROM "longlist"
ORDER BY "rating" DESC;

-- 评分相同的书，再按票数降序排列
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC;

-- 排序后，最多返回 10 行
SELECT "title", "rating", "votes"
FROM "longlist"
ORDER BY "rating" DESC, "votes" DESC
LIMIT 10;
```

多个排序项按从左到右的顺序比较，只有前面的值相同时才比较后面的值。**每个排序项各自指定方向**；`ORDER BY "rating", "votes" DESC` 表示评分升序、票数降序。

如果所有排序项都相同，这些行之间的相对顺序仍不确定。因此，取“前 10 行”可能截断并列记录，也不等于返回“前 10 个不同评分”。SQLite 默认升序时把 `NULL` 放在非空值之前，降序时放在之后。

`ORDER BY 2` 也可以表示按 `SELECT` 中的第二列排序；直接写列名更便于阅读和修改。[^select]

### OFFSET：跳过开头的行

**`OFFSET`** 与 `LIMIT` 配合，表示先跳过多少行，再返回最多多少行。

```sql
-- 按书名排序，跳过前 10 行，再取最多 10 行
SELECT "title"
FROM "longlist"
ORDER BY "title"
LIMIT 10 OFFSET 10;
```

这里跳过的是排序结果中的前 10 行，返回第 11～20 行；不足时只返回剩余行。分页时需要一致的排序规则；如果排序值有重复，应继续增加能区分记录的排序项。[^select]

## 聚合函数：把多行汇总成一个结果

聚合函数根据多行数据计算一个结果。本周不涉及分组，因此下列聚合查询会把整张表，或 `WHERE` 筛选后留下的行，汇总成一行。

| 函数 | 作用 | 空值与没有可统计值时的行为 |
|---|---|---|
| **`AVG(列)`** | 计算平均值 | 跳过 `NULL`；没有非空值时返回 `NULL` |
| **`MIN(列)`** | 取最小值 | 跳过 `NULL`；没有非空值时返回 `NULL` |
| **`MAX(列)`** | 取最大值 | 跳过 `NULL`；没有非空值时返回 `NULL` |
| **`SUM(列)`** | 求和 | 跳过 `NULL`；没有非空值时返回 `NULL` |
| **`COUNT(*)`** | 统计行数 | 每行都计入；没有行时返回 `0` |
| **`COUNT(列)`** | 统计指定列的非空值个数 | 跳过 `NULL`；没有非空值时返回 `0` |

**`ROUND(数值, 位数)`** 对数值四舍五入。它是普通函数，不是聚合函数，可以用来处理聚合后的结果。

```sql
-- 所有书的平均评分
SELECT AVG("rating")
FROM "longlist";

-- 先计算平均评分，再四舍五入到小数点后两位
SELECT ROUND(AVG("rating"), 2)
FROM "longlist";

-- 最低评分与最高评分
SELECT MIN("rating"), MAX("rating")
FROM "longlist";

-- 所有书的评分票数总和
SELECT SUM("votes")
FROM "longlist";

-- 总行数
SELECT COUNT(*)
FROM "longlist";

-- 有译者信息的行数
SELECT COUNT("translator")
FROM "longlist";

-- 只计算 2023 年入围书籍的平均评分
SELECT AVG("rating")
FROM "longlist"
WHERE "year" = 2023;
```

`COUNT(*)` 数的是行，`COUNT("translator")` 数的是译者列中非空的值。**`COUNT(列)` 不会自动去重**：多行出现同一个译者，仍会分别计数。

`ROUND(AVG("rating"), 2)` 先得到一个平均值，再进行舍入；省略第二个参数时，按零位小数舍入。它不保证显示时固定保留两个小数位，例如结果可能显示为 `4.1`。

`MIN` 和 `MAX` 也可以用于文本，取的是按文本比较规则排在最前、最后的值，不是最短、最长的文本。例如 `MAX("title")` 不表示最长书名。

SQLite 的 `AVG` 会把不能解释为数值的非空文本按 `0` 参与计算，不能把“跳过 `NULL`”理解为“跳过所有非数值内容”。本周对评分、票数等数值列进行聚合。[^aggregate][^functions]

## AS：给结果列起别名

**`AS`** 为查询结果中的列指定显示名称，不修改数据库中原有的列名或数据。

```sql
-- 将计算结果的列标题命名为 average rating
SELECT ROUND(AVG("rating"), 2) AS "average rating"
FROM "longlist";
```

这条查询返回一行、一列，列标题是 `average rating`，值是舍入后的平均评分。

别名含空格时要使用双引号；不含空格的普通名称也统一写为 `AS "average_rating"`，与本笔记的标识符格式保持一致。`AS` 还可以给表起别名，后续多表查询会用到。[^select]

## DISTINCT：去掉重复值

**`DISTINCT`** 放在 `SELECT` 后面时，对要返回的整行结果去重；放在单参数聚合函数内部时，先对输入值去重，再进行聚合。

```sql
-- 查看不同的出版社名称
SELECT DISTINCT "publisher"
FROM "longlist";

-- 查看不同的“年份、出版社”组合
SELECT DISTINCT "year", "publisher"
FROM "longlist";

-- 统计不同出版社的数量
SELECT COUNT(DISTINCT "publisher")
FROM "longlist";

-- 仍然统计出版社列中的非空值个数，没有对出版社去重
SELECT DISTINCT COUNT("publisher")
FROM "longlist";
```

`SELECT DISTINCT "year", "publisher"` 只删除这两列都相同的重复结果。同一出版社如果出现在不同年份，仍会保留多行。

**`COUNT(DISTINCT "publisher")` 与 `SELECT DISTINCT COUNT("publisher")` 含义不同。** 前者统计不同的非空出版社数量；后者先统计非空出版社值的个数，再对只有一行的汇总结果去重，计数不会改变。

`SELECT DISTINCT "publisher"` 会把多个 `NULL` 合并为一个；`COUNT(DISTINCT "publisher")` 仍然不统计 `NULL`。

与 `DISTINCT` 相对的默认行为是 **`ALL`**，表示保留重复行。`SELECT ALL "title" FROM "longlist";` 与不写 `ALL` 的查询相同，通常省略。[^select][^aggregate]

## 组合查询的书写顺序

前面各子句组合使用时，按下面的顺序书写。方括号表示可选内容，不是要输入的 SQL 字符：

```text
SELECT [DISTINCT] 列或表达式
FROM 表
[WHERE 条件]
[ORDER BY 排序项]
[LIMIT 行数 [OFFSET 跳过行数]];
```

| 部分 | 负责什么 |
|---|---|
| `SELECT` | 返回哪些列或计算结果 |
| `DISTINCT` | 是否删除重复的结果行 |
| `FROM` | 从哪里读取数据 |
| `WHERE` | 保留哪些行 |
| `ORDER BY` | 结果按什么顺序排列 |
| `LIMIT`、`OFFSET` | 返回多少行、跳过多少行 |

这个骨架适用于本周从表中读取数据的查询。SQLite 也允许不写 `FROM`、直接计算表达式，例如 `SELECT 1 + 1;`，所以 `FROM` 并非所有 `SELECT` 语句的必需部分。

```sql
-- 查看 2023 年入围、评分超过 4.0 的书，按评分和票数降序取前 5 行
SELECT "title", "rating", "votes"
FROM "longlist"
WHERE "year" = 2023 AND "rating" > 4.0
ORDER BY "rating" DESC, "votes" DESC
LIMIT 5;
```

理解本周的简单查询时，可以按以下逻辑阅读：

1. `FROM` 确定来源数据。
2. `WHERE` 筛选行。
3. 计算 `SELECT` 中的结果；存在聚合时，对筛选后留下的行进行汇总。
4. 存在 `DISTINCT` 时，对结果去重。
5. `ORDER BY` 排序。
6. 应用 `OFFSET` 跳过行，再按 `LIMIT` 限制返回行数。

**书写顺序不等于逻辑处理顺序；这里的逻辑过程也不代表 SQLite 实际执行查询的步骤。** 写查询时仍须遵守固定的子句顺序，例如 `WHERE` 在 `ORDER BY` 之前，`LIMIT` 在最后。[^select]

## 官方资料

[^course]: [CS50 SQL · Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)
[^keywords]: [SQLite · SQL Keywords](https://www.sqlite.org/lang_keywords.html)
[^select]: [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
[^expressions]: [SQLite · SQL Language Expressions](https://www.sqlite.org/lang_expr.html)
[^datatype]: [SQLite · Datatypes：文本比较规则](https://www.sqlite.org/datatype3.html#collating_sequences)
[^aggregate]: [SQLite · Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)
[^functions]: [SQLite · Built-in Scalar SQL Functions](https://www.sqlite.org/lang_corefunc.html)
