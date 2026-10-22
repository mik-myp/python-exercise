# Week 1 · Relating（关联）

## 从单表查询到多表关系

本周把作者、图书、评分等分别存表，通过编号关联，减少同一资料随多条记录重复保存。

<a href="images/single-table-redundancy.jpg"><img src="images/single-table-redundancy.jpg" alt="单表中同一作者姓名随着多本图书重复出现，示例中的 Olga Tokarczuk 对应两本书" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

`name`（作者姓名）随两本 `title`（书名）重复出现；分表后仍需保留“谁写了哪本书”的关系。

**不能靠行的位置关联**：第一行作者不一定写了第一行图书，必须匹配有明确含义的字段。

本周使用两个[课堂数据库](../lecture-source/README.md)：

| 数据库 | 内容 | 使用场景 |
|---|---|---|
| `longlist.db` | 图书、作者、出版社、译者、评分及关联表 | 子查询、集合运算、分组和图书关联 |
| `sea_lions.db` | 海狮及迁徙信息 | 对比不同连接方式 |

从项目根目录打开图书数据库：

```sh
cd sql-exercise/cs50-sql/week-1/lecture-source
sqlite3 -readonly longlist.db
```

查看表结构与显示设置：

```text
.headers on
.mode column
.tables
.schema books
.schema authored
```

点命令不加分号，SQL 以分号结束。**本周 `longlist.db` 是多表版，与 Week 0 不同。**

图书数据库包含以下表：

| 表 | 作用 | 本周常用列 |
|---|---|---|
| `books` | 图书 | `id`、`title`、`publisher_id`、`year` |
| `authors` | 作者 | `id`、`name` |
| `authored` | 记录哪位作者写了哪本书 | `author_id`、`book_id` |
| `publishers` | 出版社 | `id`、`publisher` |
| `translators` | 译者 | `id`、`name` |
| `translated` | 记录哪位译者翻译了哪本书 | `translator_id`、`book_id` |
| `ratings` | 每一条评分记录 | `book_id`、`rating` |

`books.year` 是入围年份；`ratings` 一行是一条评分。本周重新统计评分，与 Week 0 的现成分数不保证相同。

## 从题意确定结果中一行的含义

**先确定最终一行代表什么**，再选来源、筛选、关联或统计：

| 需求 | 结果中一行代表什么 | 需要解决的问题 |
|---|---|---|
| 查看一本书的各条评分 | 一条评分记录 | 找到图书编号并筛选评分 |
| 在评分旁边显示书名 | 一条评分与其图书的匹配组合 | 关联两张表中的信息 |
| 查看所有评分的整体平均值 | 全部评分的一个统计结果 | 对输入的多行聚合 |
| 查看每本书的平均分 | 一本书的一个统计结果 | 按图书分组，再分别聚合 |
| 查两位译者都参与翻译的图书 | 一份合作图书名单中的一本书 | 分别得到名单，再比较共同编号 |

这些操作可以组合。“涉及两张表”不必然要连接，“每本书”也不必然要分组。

## 一对一、一对多与多对多

关系描述一个对象能对应多少个另一类对象，取决于业务规则，而非当前恰好有几行。

### 一对一

一对一（one-to-one）：双方各至多对应一个。图中假设一位作者只写一本书、一本书只有一位作者。

<a href="images/one-to-one.png"><img src="images/one-to-one.png" alt="一对一示意：一位作者对应一本书，一本书对应一位作者" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

`author` 是作者，`book` 是图书；这是关系演示，是否允许缺少对象还要读 ER 图符号。

### 一对多

一对多（one-to-many）：一方可对应多个，反向至多一个。图中假设作者可写多本书，每本书只有一位作者。

<a href="images/one-to-many.png"><img src="images/one-to-many.png" alt="一对多示意：同一位作者对应多本图书" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

本库的出版社与图书也是一对多：`books.publisher_id` 指向所属出版社。

### 多对多

多对多（many-to-many）：双方都可对应多个。作者可写多本书，一本书也可由多位作者合著。

<a href="images/many-to-many.png"><img src="images/many-to-many.png" alt="多对多示意：作者可以创作多本书，图书也可以由多位作者合著" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

本库用 `authored` 关联表保存每个“作者—图书”组合。

## ER 图：读懂关系及数量限制

ER 图（实体关系图）画出对象与关系。乌鸦脚表示法用线端符号标记最少、最多关联数量：

<a href="images/crow-foot-symbols.png"><img src="images/crow-foot-symbols.png" alt="乌鸦脚的基本符号：圆圈表示零，竖线表示一，分叉表示多" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

圆圈表示允许为零，分叉表示可以为多；符号组合如下：

| 两个符号的组合 | 含义 |
|---|---|
| 圆圈与竖线 | 零或一 |
| 两条竖线 | 恰好一 |
| 圆圈与乌鸦脚 | 零或多 |
| 竖线与乌鸦脚 | 一或多 |

**从一个实体出发，读另一端的符号**：作者出发看图书端，问的是“一位作者能对应几本书”；反向再读一次。

下图两端均为“一或多”，表示双方都至少有一个关联对象。

<a href="images/er-many-to-many.png"><img src="images/er-many-to-many.png" alt="作者与图书的两端都是一或多，表示每位作者至少对应一本书，每本书至少对应一位作者" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

本周图书数据库的关系概览如下：

<a href="images/longlist-er.png"><img src="images/longlist-er.png" alt="图书数据库的 ER 图：作者、出版社、译者、图书和评分之间的关系" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

`wrote`、`published`、`translated`、`has` 分别表示创作、出版、翻译和拥有评分。按图示：

- 一位作者至少写一本书，一本书至少由一位作者创作。
- 一家出版社至少对应一本书，每本书对应一家出版社。
- 一本书可以没有译者，也可以有多位译者；数据库中的每位译者至少对应一本书。
- 一本书可以没有评分，也可以有多条评分；每条评分对应一本书。

ER 图表达设计意图，实际约束看 `.schema`；Week 2 再学习如何定义。

## 键：通过标识符建立联系

### 主键

**主键**（primary key）唯一标识一条记录，如 `books.id`、`authors.id`。不一定叫 `id`，也可以由多列组成。

ISBN 标识出版版本；本库实际主键是 `books.id`，不是 `isbn`。

### 外键

**外键**（foreign key）引用另一表（也可同表）受唯一性约束的键；本周主要引用主键：

- `books.publisher_id` 引用 `publishers.id`。
- `ratings.book_id` 引用 `books.id`。

外键值可重复；**列同名不自动关联，异名也能关联**。用 `.schema` 核对定义。[^foreignkeys]

<a href="images/books-ratings-keys.jpg"><img src="images/books-ratings-keys.jpg" alt="图书与评分通过图书标识符关联，一本书可以对应多条评分" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

图用 ISBN 演示；本库对应的是 `books.id` 与 `ratings.book_id`，必须比较同一种标识。

### 关联表

**关联表**（junction table）把多对多拆成两个一对多；`authored` 每行是一组作者与图书的关系：

```sql
SELECT "author_id", "book_id"
FROM "authored"
LIMIT 5;
```

<a href="images/authored-junction.jpg"><img src="images/authored-junction.jpg" alt="authored 关联表分别保存作者和图书的标识符，用于表达多对多关系" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

两个编号分别指向作者和图书，数值相同不代表同一对象；`translated` 同理。

## 子查询：把一次查询的结果用于另一次查询

**子查询**把一次查询的结果用于另一次查询。先看它提供一个值、一列名单，还是多列表，再看外层如何使用。

查 Fitzcarraldo Editions 的图书：先从 `publishers` 取得编号。

```sql
SELECT "id"
FROM "publishers"
WHERE "publisher" = 'Fitzcarraldo Editions';
```

得到 `5`。嵌入外层，不必写死编号：

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

**一个编号可对应多本书**；子查询只提供条件值，不把外层压缩成一行。这是读法，不是执行顺序保证。

要最新入围年份的**全部**图书，先求年份最大值，再筛选明细：

```sql
SELECT "id", "title", "year"
FROM "books"
WHERE "year" = (
    SELECT MAX("year")
    FROM "books"
)
ORDER BY "title" ASC, "id" ASC;
```

`MAX` 得到 `2023`，外层返回 13 本书；`LIMIT 1` 只能取一本，不能代替全部并列明细。

同一个图书编号，可以用于查评分明细，也可以用于统计：

```sql
-- 逐条查看评分
SELECT "rating"
FROM "ratings"
WHERE "book_id" = (
    SELECT "id"
    FROM "books"
    WHERE "title" = 'In Memory of Memory'
);

-- 将这本书的评分汇总成一个平均值
SELECT AVG("rating") AS "average rating"
FROM "ratings"
WHERE "book_id" = (
    SELECT "id"
    FROM "books"
    WHERE "title" = 'In Memory of Memory'
);
```

第一条一行一条评分，第二条汇总成一行；**是否聚合看外层操作，不看有没有子查询**。无评分时，平均值为 `NULL`。

**`=` 后的标量子查询应提供一个值**，不能默认姓名、书名唯一。SQLite 对零行取 `NULL`、多行取第一行；不要靠此丢弃候选，可能多值时用 `IN`。[^expressions]

[子查询源码](../lecture-source/nested.sql)使用的部分书名、出版社与笔记不同，查询结构相同。

## IN：匹配子查询返回的多个值

**`IN` 判断当前值是否属于名单**；后面的子查询应返回一列，可有多行。

查询 Fernanda Melchor 创作的所有图书：

```sql
SELECT "title"
FROM "books"
WHERE "id" IN (
    SELECT "book_id"
    FROM "authored"
    WHERE "author_id" = (
        SELECT "id"
        FROM "authors"
        WHERE "name" = 'Fernanda Melchor'
    )
);
```

三层的输入、输出：

| 层次 | 提供什么 | 当前结果 |
|---|---|---|
| `authors` | 作者编号，一个值 | `24` |
| `authored` | 这位作者创作的图书编号，一列名单 | `14`、`48` |
| `books` | 编号属于名单的图书 | `Paradais`、`Hurricane Season` |

中层有多个图书编号，因此外层用 `IN`。未指定排序，不保证展示顺序。

反查《Flights》的全部作者，也让关联表提供名单：

```sql
SELECT "name"
FROM "authors"
WHERE "id" IN (
    SELECT "author_id"
    FROM "authored"
    WHERE "book_id" = (
        SELECT "id"
        FROM "books"
        WHERE "title" = 'Flights'
    )
);
```

当前恰好一位作者；`IN` 仍保留“查全部”的语义。

**名单中同一编号重复，不会让 `IN` 的外层行重复**；`JOIN` 则输出匹配组合。`NOT IN` 的名单含 `NULL` 时，未匹配值也可能被排除。[^expressions]

`FROM (子查询)` 提供可有多列的表状结果，后面的独立排名会用到。

## JOIN：按条件把记录关联起来

要在同一行显示相关来源的信息，用 **`JOIN` 按条件配对记录**；连接本身不统计。

先切换到记录较少的海狮数据库：

```text
.quit
```

在同一个 `lecture-source/` 目录的终端运行：

```sh
sqlite3 -readonly sea_lions.db
```

`sea_lions` 保存 `id`、`name`（名字）、`species`（物种）；`migrations` 保存相应编号的 `distance`（距离）、`days`（天数）。

<a href="images/sea-lions-tables.jpg"><img src="images/sea-lions-tables.jpg" alt="海狮数据库两张表：sea_lions 记录海狮资料，migrations 记录迁徙信息，id 用于匹配" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

左表 6 行、右表 8 行，共有 5 个相同编号；两边都有未匹配记录。

### INNER JOIN：只返回匹配记录

```sql
SELECT *
FROM "sea_lions"
JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

**`ON` 写匹配条件**；`表名.列名` 明确来源，避免两表都有 `id` 时混淆。

`JOIN` 等同于 `INNER JOIN`，这里只返回 5 个匹配组合。`*` 显示两表全部列，包含两个来源的 `id`；也可只选需要的列：

```sql
SELECT "sea_lions"."name", "migrations"."distance", "migrations"."days"
FROM "sea_lions"
INNER JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

连接不改原表，也不要求字段同名，关键是匹配条件正确。[^select]

### LEFT、RIGHT 与 FULL JOIN：保留未匹配记录

| 连接方式 | 保留哪些记录 | 没有匹配时 |
|---|---|---|
| `INNER JOIN` | 两边匹配的组合 | 不返回该记录 |
| `LEFT JOIN` | 匹配组合，以及左表未匹配记录 | 右侧列补 `NULL` |
| `RIGHT JOIN` | 匹配组合，以及右表未匹配记录 | 左侧列补 `NULL` |
| `FULL JOIN` | 匹配组合，以及两边各自未匹配记录 | 缺少的一侧补 `NULL` |

```sql
-- 保留所有海狮：当前数据返回 6 行
SELECT *
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";

-- 保留所有迁徙记录：当前数据返回 8 行
SELECT *
FROM "sea_lions"
RIGHT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";

-- 保留两边全部编号：当前数据返回 9 行
SELECT *
FROM "sea_lions"
FULL JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

左、右按 `JOIN` 前后区分。外连接的 `OUTER` 可省略，如 `LEFT OUTER JOIN`。

SQLite 自 **3.39.0（2022-06-25）** 支持 `RIGHT`、`FULL JOIN`；终端与 Navicat 的引擎版本可能不同，可执行下式确认。[^rightfull]

```sql
SELECT SQLITE_VERSION();
```

### NATURAL JOIN：按全部同名列自动匹配

```sql
SELECT *
FROM "sea_lions"
NATURAL JOIN "migrations";
```

目前仅 `id` 同名，因此返回 5 行、5 列，共同的 `id` 只显示一次。

**它匹配全部同名列**；新增同名列就会改变条件，明确关系时优先写 `JOIN ... ON ...`。[^select]

### ON 与 WHERE：匹配条件和结果筛选

外连接中，条件在 `ON` 还是 `WHERE`，会影响未匹配行：

```sql
-- 保留全部海狮，只关联距离超过 1500 的迁徙信息
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
    AND "migrations"."distance" > 1500;

-- 先连接，再筛掉距离不大于 1500 或距离为 NULL 的结果行
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
WHERE "migrations"."distance" > 1500;
```

第一条保留全部 6 只海狮，不满足距离条件的右侧补 `NULL`；第二条仅剩 Spot、Mabel，补空行也被 `WHERE` 排除。[^select]

[连接源码](../lecture-source/joins.sql)。

### 一对多连接：图书与评分

先 `.quit`，再运行 `sqlite3 -readonly longlist.db`；以下均用图书库。

每条评分旁显示书名，用图书编号匹配；`AS b`、`AS r` 是本次查询的表别名。

```sql
SELECT "b"."id", "b"."title", "r"."rating"
FROM "books" AS "b"
JOIN "ratings" AS "r"
    ON "r"."book_id" = "b"."id"
WHERE "b"."id" = 1
ORDER BY "r"."rating" DESC;
```

返回 `Boulder` 的 2,779 条评分，前三行均为 `1 | Boulder | 5`；相同显示值可以来自不同评分记录。

**一对多连接会让同一本书出现多次**；先确认要评分明细还是图书名单，再决定是否聚合、去重。[^select]

**同一对象、同一年是匹配条件，不是分组要求。** 多个条件用 `ON ... AND ...`；只有需要汇总时才考虑 `GROUP BY`。

假设 A、B 各有对象 `1` 在 2000、2001 年的记录，仅按编号连接会有四种组合：

| A 的年份 | B 的年份 | 只要求对象编号相同 | 还要求年份相同 |
|---|---|---|---|
| 2000 | 2000 | 保留 | 保留 |
| 2000 | 2001 | 保留 | 排除 |
| 2001 | 2000 | 保留 | 排除 |
| 2001 | 2001 | 保留 | 保留 |

对应匹配条件（假设编号列叫 `object_id`，年份列叫 `year`）：

```text
ON a.object_id = b.object_id
   AND a.year = b.year
```

补上年份相同，四种组合变两种；事后分组不能修复跨年配错。

### IN 与 JOIN：成员筛选和匹配组合

“收到过 5 分的图书，每本一次”：让评分表提供候选编号即可。

```sql
SELECT "id", "title"
FROM "books"
WHERE "id" IN (
    SELECT "book_id"
    FROM "ratings"
    WHERE "rating" = 5
)
ORDER BY "id" ASC;
```

返回 75 本书；`Boulder` 的编号即使在名单中重复，外层也只保留一次。

如果改成连接，并只输出图书信息：

```sql
SELECT "b"."id", "b"."title"
FROM "books" AS "b"
JOIN "ratings" AS "r"
    ON "r"."book_id" = "b"."id"
WHERE "r"."rating" = 5
ORDER BY "b"."id" ASC;
```

返回 69,371 个匹配，`Boulder` 出现 203 次。若只要图书名单，可对编号和书名 `SELECT DISTINCT`；若要评分明细，保留匹配。

### 通过关联表连接作者与图书

作者与图书经过 `authored` 连接，不能直接用 `books.id = authors.id`：

```sql
SELECT "b"."title", "a"."name"
FROM "books" AS "b"
JOIN "authored" AS "ab"
    ON "ab"."book_id" = "b"."id"
JOIN "authors" AS "a"
    ON "a"."id" = "ab"."author_id"
WHERE "b"."title" = 'Flights';
```

匹配路径：`books.id → authored.book_id / authored.author_id → authors.id`。

若一本书有三位作者，再连评分，每条评分会匹配三位作者，直接计数放大三倍。**分组不会自动修复重复统计**；需按统计对象决定先筛选、去重或汇总。

## 集合运算：组合多个查询的结果

要比较独立查出的名单，用**集合运算**；比较单位是每边输出的整行。

`JOIN` 横向配相关记录；集合比较或拼接已有结果。以下仍用图书库。

| 运算符 | 含义 | 是否去重 |
|---|---|---|
| `INTERSECT` | 两边都出现的行 | 是 |
| `UNION` | 任意一边出现的行 | 是 |
| `UNION ALL` | 拼接两边所有行 | 否 |
| `EXCEPT` | 左边有、右边没有的行 | 是 |

两边列数相同，按位置比较同类信息，不按列名对齐；整条语句末尾才加分号。最终排序、截取写在末尾；各自排名需先封装子查询。[^select]

### INTERSECT：交集

<a href="images/sets-intersection.png"><img src="images/sets-intersection.png" alt="作者与译者集合的重合区域，表示同时出现在两边的姓名" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

```sql
SELECT "name"
FROM "translators"
INTERSECT
SELECT "name"
FROM "authors";
```

返回共同姓名 `Ngũgĩ wa Thiong'o`。此处按姓名演示；同名未必同人，两表各自的局部编号也不能直接比较身份。

查 Sophie Hughes 与 Margaret Jull Costa 都参与翻译的书，改为比较同一套图书编号：

```sql
SELECT "title"
FROM "books"
WHERE "id" IN (
    SELECT "book_id"
    FROM "translated"
    WHERE "translator_id" = (
        SELECT "id"
        FROM "translators"
        WHERE "name" = 'Sophie Hughes'
    )
    INTERSECT
    SELECT "book_id"
    FROM "translated"
    WHERE "translator_id" = (
        SELECT "id"
        FROM "translators"
        WHERE "name" = 'Margaret Jull Costa'
    )
);
```

逐层结果：

| 查询部分 | 提供什么 | 当前结果 |
|---|---|---|
| Sophie Hughes 对应的 `translated` 记录 | 图书编号名单 | `14`、`48`、`50`、`63` |
| Margaret Jull Costa 对应的 `translated` 记录 | 图书编号名单 | `50` |
| 两份名单的 `INTERSECT` | 两边共有的图书编号 | `50` |
| 最外层 `books` 查询 | 共有编号对应的书名 | `Mac and His Problem` |

先求共同编号，外层 `IN` 再取书名；允许合作图书有多本。

**同一行 `AND` 不等于跨记录交集**：一行 `translated` 只有一位译者，不能同时等于两人的编号；这里要同一本书分别出现在两人的关系记录中。

### UNION 与 UNION ALL：并集与保留重复的拼接

<a href="images/sets-union.png"><img src="images/sets-union.png" alt="作者和译者两个集合的全部区域，包含重合部分" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

```sql
-- 相同姓名只保留一次
SELECT "name"
FROM "translators"
UNION
SELECT "name"
FROM "authors";

-- 保留每个来源的行，两个来源共有的姓名会出现多次
SELECT "name"
FROM "translators"
UNION ALL
SELECT "name"
FROM "authors";
```

**去重比较整行值**：多选一列，比较对象就变了。

```sql
SELECT 'author' AS "profession", "name"
FROM "authors"
UNION
SELECT 'translator' AS "profession", "name"
FROM "translators";
```

同一姓名会保留 `author`、`translator` 两行，因为职业不同。取名单交集时也一样：若同时选出不同成本或分数，它们会一起参与比较。

### EXCEPT：差集

<a href="images/sets-difference.png"><img src="images/sets-difference.png" alt="作者集合中去掉与译者重合的部分，保留只在作者表中出现的姓名" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

```sql
SELECT "name"
FROM "authors"
EXCEPT
SELECT "name"
FROM "translators";
```

左减右；交换两边就变成只在译者表中出现的姓名。

集合比较把两个 `NULL` 视为相同，与 `WHERE` 的普通等值比较不同；需要顺序仍要 `ORDER BY`。[^select]

[集合源码](../lecture-source/sets.sql)。

## GROUP BY：分别汇总每一组

全部评分求一个平均值，只用聚合：

```sql
SELECT ROUND(AVG("rating"), 2) AS "average rating"
FROM "ratings";
```

604,173 条评分汇总为 `3.84`。每条评分是一个样本，不是每本书权重相同。

改为“每本书一个平均分”，用 **`GROUP BY`** 按编号分组：

```sql
SELECT "book_id", AVG("rating") AS "average rating"
FROM "ratings"
GROUP BY "book_id"
ORDER BY "book_id" ASC;
```

返回 78 组；下表用书名、条数帮助读结果，SQL 只输出编号和未舍入平均分。

| 图书编号 | 对应图书 | 参加统计的评分条数 | 平均分（显示两位小数） |
|---|---|---|---|
| `1` | `Boulder` | 2,779 | `3.77` |
| `2` | `Whale` | 175 | `3.97` |

**`GROUP BY` 决定哪些行一起算，`AVG` 决定算什么**。

保留明细不分组；只去重用 `DISTINCT`；只排列用 `ORDER BY`。

同一个分组还可以计算多个汇总值：

```sql
SELECT "book_id",
       COUNT(*) AS "rating rows",
       COUNT("rating") AS "rated rows",
       ROUND(AVG("rating"), 2) AS "average rating"
FROM "ratings"
GROUP BY "book_id";
```

`COUNT(*)` 数组内行，`COUNT(rating)` 数非空评分，`AVG` 跳过空值。**评分表中不存在的图书，不会自动生成组**；需从图书表左连接。[^aggregate]

按编号避免合并同名书；“每家出版社每年”则按 `publisher_id, year` 的组合分组。分组键定义统计单位，连接条件定义配对规则。

### HAVING：按聚合结果筛选组

只保留整本书平均分大于 4.0 的组，用 **`HAVING`** 筛选聚合结果：

```sql
SELECT "book_id", ROUND(AVG("rating"), 2) AS "average rating"
FROM "ratings"
GROUP BY "book_id"
HAVING AVG("rating") > 4.0
ORDER BY "average rating" DESC, "book_id" ASC;
```

判断用未舍入的平均值，`ROUND` 只控制显示；按显示值降序，同值按编号。

SQLite 允许 `HAVING` 使用本例别名，但别名是舍入后的值：如 `4.004 → 4.00`，便不再大于 4。按题意决定比较口径。[^select]

### WHERE 与 HAVING 的分工

**`WHERE` 筛输入行，`HAVING` 筛统计组**。只看 2023 年入围书，再保留平均分大于 4 的组：

```sql
SELECT "b"."id", "b"."title",
       ROUND(AVG("r"."rating"), 2) AS "average rating"
FROM "books" AS "b"
JOIN "ratings" AS "r"
    ON "r"."book_id" = "b"."id"
WHERE "b"."year" = 2023
GROUP BY "b"."id", "b"."title"
HAVING AVG("r"."rating") > 4.0
ORDER BY "average rating" DESC, "b"."id" ASC;
```

年份限制输入范围；不能用 `WHERE rating > 4` 代替平均分条件，否则会先丢掉低分。

假设一本书只有 `5`、`3` 两条评分：

| 条件放在哪里 | 参与平均的评分 | 结果 |
|---|---|---|
| `HAVING AVG(rating) > 4` | 5、3 → 平均 4 | 整组被排除 |
| `WHERE rating > 4` 后求平均 | 5 → 平均 5 | 已改变样本 |

完整查询中各操作的职责：

| 需求中的信息 | 对应操作 | 结果含义 |
|---|---|---|
| 返回书名和评分统计 | 关联 `books`、`ratings` | 每条评分带上所属图书信息 |
| 仅限 2023 年入围图书 | `WHERE b.year = 2023` | 限定参加统计的评分所属图书 |
| 每本书一个平均分 | `GROUP BY` 与 `AVG` | 每组产生一本书的统计 |
| 整本书平均分大于 4 | `HAVING` | 保留符合要求的统计组 |
| 平均分降序，同分按编号 | `ORDER BY` | 安排最终结果顺序 |

当前得到 3 行：

| id | title | average rating |
|---|---|---|
| 11 | Still Born | 4.14 |
| 5 | Time Shelter | 4.06 |
| 10 | Pyre | 4.04 |

**结果中的非聚合列应属于分组依据**。本例按编号和书名分组；避免依赖 SQLite 对未分组、未聚合列的宽松取值规则。[^select]

### 左连接后的计数

没有评分的书也要显示，从 `books` 左连接：

```sql
SELECT "b"."id", "b"."title", COUNT("r"."book_id") AS "rating count"
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r"
    ON "r"."book_id" = "b"."id"
GROUP BY "b"."id", "b"."title"
ORDER BY "b"."id" ASC;
```

无匹配时：`COUNT(r.book_id) = 0`；`COUNT(*) = 1`，后者把左连接保留的补空行也算入。

[分组源码](../lecture-source/groups.sql)。

## 独立选出两份前十名单，再求交集

找同时进入“入围年份最新前十”和“书名字母顺序最靠前十本”的书：**先各自选十本，再取交集**。

两份名单按各自排名的编号如下，加粗为共同图书：

| 名单 | 各自选出的十个图书编号 |
|---|---|
| 入围年份最新 | **12**、**1**、6、7、13、10、4、11、8、3 |
| 书名字母顺序最靠前 | 22、**12**、23、30、53、31、**1**、54、26、77 |

```sql
SELECT "id", "title"
FROM (
    SELECT "id", "title", "year"
    FROM "books"
    ORDER BY "year" DESC, "title" ASC, "id" ASC
    LIMIT 10
)
INTERSECT
SELECT "id", "title"
FROM (
    SELECT "id", "title"
    FROM "books"
    ORDER BY "title" ASC, "id" ASC
    LIMIT 10
)
ORDER BY "title" ASC, "id" ASC;
```

`FROM` 子查询各自选出十本；外层只取 `id, title` 比较，内层的年份不参与交集。计算得分或成本排名时也可这样处理。

当前交集为：

| id | title |
|---|---|
| 12 | A System So Magnificent It Is Blinding |
| 1 | Boulder |

末尾排序只安排交集结果。**各自前十的 `ORDER BY`、`LIMIT` 要放进各自子查询**，不能直接写在 `INTERSECT` 两边。[^select]

## 多表与分组查询的书写顺序

```text
SELECT [DISTINCT] 列或表达式
FROM 来源表
[JOIN 其他表 ON 匹配条件]
[WHERE 行条件]
[GROUP BY 分组列]
[HAVING 组条件]
[ORDER BY 排序项]
[LIMIT 行数 [OFFSET 跳过行数]];
```

逻辑读法：来源与连接 → 筛行 → 分组聚合 → 筛组 → 选列、去重 → 排序、截取。**不代表实际执行步骤**。

## 从一道题组织查询步骤

卡住时，先写出结果中一行的含义；把提供编号、名单或统计的查询单独执行，再组合。

| 要解决的问题 | 操作 | 检查什么 |
|---|---|---|
| 只算当前行的值 | 表达式、`ROUND` | 是否误把逐行计算当聚合 |
| 一批记录算一次 / 每组各算一次 | 聚合 / `GROUP BY` + 聚合 | 样本、统计单位是否正确 |
| 筛输入行 / 筛统计组 | `WHERE` / `HAVING` | 是否提前丢掉不该丢的样本 |
| 需要相关字段或匹配明细 | `JOIN ... ON ...` | 条件是否完整，行数是否扩展 |
| 只判断是否在名单 | `IN (子查询)` | 是否只需成员筛选 |
| 需要另一查询提供值、名单或表 | 子查询 | 输出形态与外层用法是否匹配 |
| 比较两份结果 | 集合运算 | 是否只选了要比较的身份字段 |

后续：Week 2 定义表和约束；Week 4 视图、CTE；Week 5 索引与执行计划。

## 官方资料

本文依据 CS50 / Harvard University 的课程笔记与源码进行中文整理，复用部分查询和插图，并补充理解当前主题所需的 SQLite 语义。图片原文与来源见[图片说明](images/README.md)，完整本地示例见[课堂源码](../lecture-source/README.md)。课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；SQLite 文档作为语义核对资料。

- [CS50 SQL · Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)
- 后续范围核对：[Week 2](https://cs50.harvard.edu/sql/notes/2/)、[Week 3](https://cs50.harvard.edu/sql/notes/3/)、[Week 4](https://cs50.harvard.edu/sql/notes/4/)、[Week 5](https://cs50.harvard.edu/sql/notes/5/)、[Week 6](https://cs50.harvard.edu/sql/notes/6/)。

[^select]: [SQLite · SELECT：连接、集合、分组与未分组列](https://www.sqlite.org/lang_select.html)
[^expressions]: [SQLite · SQL Language Expressions：子查询与 IN](https://www.sqlite.org/lang_expr.html)
[^aggregate]: [SQLite · Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html)
[^foreignkeys]: [SQLite · Foreign Key Support](https://www.sqlite.org/foreignkeys.html)
[^rightfull]: [SQLite 3.39.0 发布说明](https://www.sqlite.org/releaselog/3_39_0.html)
