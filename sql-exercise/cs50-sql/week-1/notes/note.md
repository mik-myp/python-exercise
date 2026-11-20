# Week 1 · Relating（关联）复习讲义

最近更新：2026-11-20

单表拆成多张表后，查询怎样把相关记录重新组合？连接后的一行又代表什么？本周从关系和键出发，再比较子查询、连接、集合运算与分组。承接 [Week 0 的筛选、聚合与去重](../../week-0/notes/note.md)；回查题目结构可到[方法选择速查](#方法选择速查)，不要按某个词直接套 SQL。

以下示例均用 SQLite；两个课堂库的获取方式见[源码说明](../lecture-source/README.md)。不要用 Week 0 的单表版 `longlist.db` 替代本周的多表版。

| 课堂数据库 | 用来理解什么 |
|---|---|
| `longlist.db` | 图书、作者、译者、出版社、评分之间的关系；子查询、集合运算、分组 |
| `sea_lions.db` | 用很小的两张表观察 `JOIN` 如何配对记录 |

打开多表数据库先运行 `.tables` 看有哪些表，再用 `.schema 表名` 查看字段和外键。ER 图表达设计意图，实际能查什么仍以 schema 为准。

## 课堂主线

### 1. 为什么需要分表

Week 0 的单表把书、作者、出版社、评分放在同一个结果里。同一作者或出版社出现多次时，名称会随图书重复保存；之后修改名称就必须找到并修改多行，任何漏改都会留下不一致。分表把“一位作者”“一本书”等事实各放一处，再用键表达关系。

<a href="images/single-table-redundancy.jpg"><img src="images/single-table-redundancy.jpg" alt="单表中同一作者姓名随着多本图书重复出现" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

分表后不能靠显示位置关联：第一行作者不一定写了第一行图书，插入、删除或排序都可能改变显示位置。关联应使用能稳定识别对象的键，而不是两张结果表里碰巧相同的行号。

### 2. 三种关系与 ER 图

判断关系时先问业务规则：“一个对象最多能对应几个另一类对象？”不要把当前数据中恰好出现的行数当成关系定义；空表也可能有一对多设计。

| 关系 | 含义 | 图书库例子 |
|---|---|---|
| 一对一 | 双方各至多一个 | 假设每本书只有一个当前版本记录 |
| 一对多 | 一侧可对应多个另一侧 | 一家出版社可出版多本书 |
| 多对多 | 双侧都可对应多个 | 一位作者可写多本书，一本书也可有多位作者 |

<table>
<tr>
<th>一对一</th>
<th>一对多</th>
<th>多对多</th>
</tr>
<tr>
<td><a href="images/one-to-one.jpg"><img src="images/one-to-one.jpg" alt="一位作者对应一本书的一对一关系" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
<td><a href="images/one-to-many.jpg"><img src="images/one-to-many.jpg" alt="一位作者对应多本书的一对多关系" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
<td><a href="images/many-to-many.png"><img src="images/many-to-many.png" alt="作者与图书双侧都允许多条对应的多对多关系" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
</tr>
</table>

多对多通常不能只靠两张表各放一个编号来表达。若 `books` 中直接放 `author_id`，一本书只能记录一位作者；若 `authors` 中直接放 `book_id`，一位作者只能记录一本书。增加关联表后，一行改为表示一条关系，重复的对象资料留在各自实体表中。

ER 图（实体关系图）把这些业务规则画成实体和连线。乌鸦脚符号表示数量：

| 符号 | 含义 |
|---|---|
| 圆圈 | 0 |
| 竖线 | 1 |
| 乌鸦脚 | 多 |
| 竖线 + 乌鸦脚 | 1 或多 |
| 圆圈 + 乌鸦脚 | 0 或多 |

<a href="images/crow-foot-symbols.png"><img src="images/crow-foot-symbols.png" alt="乌鸦脚符号中圆圈、竖线和分叉对应的数量" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

<a href="images/longlist-er.png"><img src="images/longlist-er.png" alt="longlist 数据库中作者、出版社、译者、图书与评分的 ER 图" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

读图时先找实体和关系动词，再读两端数量。例如“出版社—出版—图书”是一对多；“作者—写—图书”和“译者—翻译—图书”允许多对多。ER 图表达设计意图，实际表结构还要看 `.schema`。

### 3. 主键、外键与关联表

**主键**标识本表中的一行；本周例子的**外键**引用另一张表的主键，表示记录之间的联系。`books.publisher_id` 是出版社编号，必须结合它引用的 `publishers.id` 才知道对应哪条出版社记录。相同数字落在不同表中，不会自动建立关系。

<a href="images/foreign-key-rating.jpg"><img src="images/foreign-key-rating.jpg" alt="官方课堂用图书与评分表示意外键如何建立一对多关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

官方课堂用图书与评分说明外键思想；本地 `longlist.db` 的实际字段是 `books.id` 与 `ratings.book_id`。一本书可以有多条评分，所以 `books` 到 `ratings` 是一对多。

先看编号，再查名称：

```sql
SELECT "id", "title", "publisher_id"
FROM "books"
LIMIT 5;
```

`publisher_id` 需要再到 `publishers.id` 中找对应记录。表达多对多时，中间表分别保存两侧主键；读者看到的每一行因此是“一条关系”，不是新的作者或图书：

<a href="images/authored-junction.jpg"><img src="images/authored-junction.jpg" alt="authored 关联表分别保存作者编号和图书编号，一行表示一条署名关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

`authored` 一行表示“某位作者写了某本书”。数值相同的两个编号不代表同一个对象：`book_id = 1` 和 `author_id = 1` 分别指向图书表和作者表。中间表会占用额外空间，但它让一条关系有自己的记录，也减少非编号资料重复；主键在本表内唯一，外键在子表内可以重复。编号是较稳定的抽象标识，通常不随意修改；若修改被引用编号，还必须处理关联表或外键动作。

### 4. 子查询与 `IN`

基本语法形态：

```text
WHERE 外层列 = (返回一行一列的子查询)
WHERE 外层列 IN (返回一列候选值的子查询)
```


子查询是放在另一条查询中的查询。先用一对多的出版社例子理解：内层负责把名称转换成出版社编号，外层再用编号筛图书。这里的 `=` 取决于内层只返回一个值；课堂样本中该名称只对应一个出版社，但名称列没有唯一约束，换数据后要重新确认。

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

`=` 的左侧要和一个值比较，所以子查询只选一列，并应能保证至多一行。SQLite 在没有行时取 `NULL`，多行时取首行；这只是 SQLite 的处理方式，不能靠它自动解决重名，许多其他数据库还会直接报错。

#### 从一个作者到一列图书编号

多对多查询多了一步。先分开看各步在提供什么：

```sql
SELECT "id" FROM "authors" WHERE "name" = 'Fernanda Melchor';
SELECT "book_id" FROM "authored" WHERE "author_id" = 24;
```

本地课堂样本的第一步返回作者编号 `24`，第二步返回图书编号 `14`、`48`（未排序时不保证顺序）。中层返回的是一列候选编号，外层要判断一本书是否在这份名单中，所以使用 `IN`：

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
)
ORDER BY "title";
```

结果是 `Hurricane Season`、`Paradais`，一行仍是一本书。内层提供作者编号，中层提供图书编号名单，外层返回标题；`IN` 只判断成员资格，不把中层的重复编号扩成外层行。按这个依赖关系读查询，不代表数据库必定逐层执行这些步骤。

这里最内层用 `=`，依赖**样本中该姓名只匹配一人**，不是因为姓名天然唯一。若题意要找特定作者，先辨认具体 ID；若题意包含所有同名作者，中层要改为 `author_id IN (...)`。课堂源码最后的嵌套 `IN` 就是多位作者的情形；运算符的选择来自子查询输出是一值还是名单。

#### 候选名单含 NULL 时，为什么 NOT IN 容易漏行

`IN` 判断是否命中名单；没有命中时，名单里的 NULL 又使“是否全都不相等”无法确定。下面用假设值比较，不是课堂库中的图书编号：

| 待判断值与候选名单 | `IN` | `NOT IN` |
|---|---|---|
| `5`，名单为 `2、3` | 假 | 真 |
| `5`，名单为 `2、NULL` | 未知 | 未知 |
| `2`，名单为 `2、NULL` | 真 | 假 |
| `5`，名单为空 | 假 | 真 |

`WHERE` 只保留为真的行，所以第二行不能通过 `NOT IN` 筛选；不能把“没有找到相同值”直接当成“确定不在名单里”。第三行已经有明确匹配，不会因另有 NULL 就变成未知。写排除查询时先核对候选列是否可能为空。

回到作者查询，内层仍应返回与左侧编号对应的一列值。若需求变成同时展示作者字段，就要用下一节的 JOIN 形成关系行；重名和一对多都可能改变候选数量，不能只凭当前输出相同判断写法可互换。

### 5. `JOIN`：把两边字段配成结果

基本语法形态：

```text
SELECT 输出列
FROM 左表
[INNER | LEFT | RIGHT | FULL] JOIN 右表
    ON 连接条件
[WHERE 筛选条件];
```


`JOIN` 为每一对满足 `ON` 的记录产生一行组合结果。下面先按同一个 `id` 配对海狮与迁徙记录，再从这一对记录中选出名称、距离和天数；只有同时需要两侧字段时，才能看出组合行带来的价值。

<a href="images/sea-lions-tables.jpg"><img src="images/sea-lions-tables.jpg" alt="海狮表和迁徙表通过相同编号建立联系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

```sql
SELECT "sea_lions"."name",
       "migrations"."distance",
       "migrations"."days"
FROM "sea_lions"
INNER JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

第一个连接的左侧由 `FROM` 决定，右侧是 `JOIN` 后的新表；继续连接时，左侧就变成前面形成的组合结果。这个结果只是本次查询的数据，不会自动保存成新表。

`INNER JOIN` 只保留匹配组合，没有对应记录的海狮不会出现。若它们也必须出现，再选择外连接：

| 连接方式 | 保留哪些记录 |
|---|---|
| `INNER JOIN` / `JOIN` | 两边匹配的组合 |
| `LEFT JOIN` | 匹配组合 + 左表未匹配记录 |
| `RIGHT JOIN` | 匹配组合 + 右表未匹配记录 |
| `FULL JOIN` | 两边全部记录 |

`RIGHT JOIN` 和 `FULL JOIN` 需要 SQLite 3.39.0 及以上；不同可视化客户端内嵌的 SQLite 引擎版本可能不同，语法报错时先确认版本。

课堂这份样本中，左表 6 行、右表 8 行，两边共有 5 个相同编号。因为本例按编号一一匹配，可从同一组数据推导：

| 结果 | 本例的行数推导 |
|---|---|
| 内连接 | 5 对匹配，得到 5 行 |
| 左连接 | 5 对匹配，加左侧 1 条未匹配，得到 6 行 |
| 右连接 | 5 对匹配，加右侧 3 条未匹配，得到 8 行 |
| 全外连接 | 5 对匹配，加两侧 4 条未匹配，得到 9 行 |

这些数字属于课堂样本，不是 JOIN 的通用计数公式。一对多连接会为一个对象产生多条匹配行，所以先查匹配基数，再决定如何解释“重复”。

外连接中，条件放在 `ON` 还是 `WHERE` 可能改变语义：

```sql
-- 保留全部海狮；不满足距离条件的右侧补 NULL
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
   AND "migrations"."distance" > 1500;

-- 先连接，再用 WHERE 筛掉距离不大于 1500 或距离为 NULL 的行
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
WHERE "migrations"."distance" > 1500;
```

两条 SQL 只移动了距离条件，却改变了没有合格迁徙记录的海狮怎样处理：放在 `ON` 中，左侧海狮仍保留，右侧补 `NULL`；放在 `WHERE` 中，补出的距离也是 `NULL`，不能通过“大于 1500”的判断，于是整行消失。前者表达“展示全部海狮，只匹配合格迁徙”，后者表达“结果只要有合格迁徙的组合”。

`NATURAL JOIN` 还会按全部同名列自动匹配，schema 改动可能改变条件；需要看清匹配依据时，明确写 `JOIN ... ON ...`。

要找没有对应迁徙记录的海狮，用 `LEFT JOIN` 保留左表，再检查右表用于匹配的非空键 `IS NULL`。不要改查可空的 `distance`，否则“有迁徙记录但距离缺失”也会被选中。多表查询结果不符时，先保留一对多两边的编号，每次加一段连接，对照哪一步新增组合或丢掉未匹配行。

同一张表也可以扮演连接的两侧。[自连接示例](../practice/01-join-and-subquery/examples.md#示例-2把同一学生的两条选课记录配成一行)给选课表起两个别名，两侧各筛一门课，再按学生编号配对。若题目要配对同一组里的不同成员，才要另判断是否排除自己、是否只保留每对的一种顺序。

#### `IN` 与 `JOIN` 的结果粒度

只判断外层记录是否属于候选集合时用 `IN`；需要输出两侧字段或逐条关系时用 `JOIN`。连接后出现多行，先看每行的主键和外键，再决定题目是否要求汇总成“一本书一行”；不要只因结果重复就加 `DISTINCT`。详细的行数变化见上面的[连接示例](#5-join把两边字段配成结果)。

### 6. 集合运算：比较两个查询结果

基本语法形态：

```text
SELECT ...
[UNION | UNION ALL | INTERSECT | EXCEPT]
SELECT ...;
```


集合运算比较两个查询的结果集，按列的位置对齐；两侧列数必须相同。SQLite 不要求对应列预先声明相同类型，也不会为集合比较统一做类型转换；因此查询虽然可能执行，设计时仍应让每列表达同一种信息，不能把人物编号和书名凑在同一列。

| 运算 | 结果 |
|---|---|
| `INTERSECT` | 两个查询都出现的行 |
| `UNION` | 合并并去重 |
| `UNION ALL` | 合并且保留重复 |
| `EXCEPT` | 左查询有、右查询没有的行 |

```sql
SELECT "name" FROM "translators"
INTERSECT
SELECT "name" FROM "authors";

SELECT 'author' AS "profession", "name" FROM "authors"
UNION
SELECT 'translator' AS "profession", "name" FROM "translators";

SELECT "name" FROM "authors"
EXCEPT
SELECT "name" FROM "translators";
```

<table>
<tr>
<th>INTERSECT</th>
<th>UNION</th>
<th>EXCEPT</th>
</tr>
<tr>
<td><a href="images/sets-intersection.png"><img src="images/sets-intersection.png" alt="作者与译者两个集合重叠的交集" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
<td><a href="images/sets-union.png"><img src="images/sets-union.png" alt="作者与译者两个集合合并后的并集" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
<td><a href="images/sets-difference.png"><img src="images/sets-difference.png" alt="作者集合减去译者集合后的差集" width="320" height="180" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a></td>
</tr>
</table>

课堂源码还将集合运算与子查询组合：分别查两位译者翻译过的 `book_id`，再用 `INTERSECT` 取两个编号集合的交集，就能找出两人共同参与翻译的图书。这比只按姓名求交集多了一层“对象身份用编号识别”的提醒。

`UNION` 去重比较的是整行。只选姓名时，同名作者和译者会被视为同一行；加上 `profession` 后，同一个姓名的作者身份和译者身份是两行不同结果。多个结果集也可以连续使用多个集合运算符，但每个结果集仍必须满足列数和类型兼容；多个运算符的优先级在 SQLite 中按出现顺序从左到右计算（标准 SQL 则给 `INTERSECT` 更高优先级），混合使用时先看数据库方言再读结果。

### 7. `GROUP BY` 与 `HAVING`

基本语法形态：

```text
SELECT 分组列或聚合结果
FROM 表
[WHERE 分组前条件]
GROUP BY 分组列
[HAVING 聚合后条件];
```


分组前先确认结果粒度：一行代表一本书的评分汇总，还是一条具体评分？`GROUP BY` 依据指定列把输入行分成组，聚合函数随后在每组内计算：

```sql
SELECT "book_id",
       COUNT("rating") AS "rating_count",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id";
```

`HAVING` 在各组的聚合值形成后筛选组，而不是提前删除组成这些组的输入行：

```sql
SELECT "book_id",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id"
HAVING "average_rating" >= 4.0
ORDER BY "average_rating" DESC;
```

本例按舍入后的展示值筛选，且使用 SQLite 支持的 `HAVING` 别名；比较的对象是舍入表达式产生的值，不是未舍入的均值。若题意要求按未舍入的均值比较，把条件写成 `HAVING AVG("rating") >= 4.0`；若迁移时要保留舍入口径，可在 `HAVING` 中直接写同一个舍入表达式。

`ORDER BY` 在分组和 `HAVING` 之后排序最终结果。`WHERE` 筛分组前的输入行，`HAVING` 筛形成后的组。

#### 左连接后的计数：数补空行、匹配记录，还是有效评分

保留所有图书再统计时，“没有评分记录”和“有记录但评分值为空”需要分别看。下面把三种计数放进同一条查询，原来的非空评分数量仍保留：

```sql
SELECT "b"."id",
       COUNT(*) AS "joined_rows",
       COUNT("r"."book_id") AS "rating_records",
       COUNT("r"."rating") AS "non_null_ratings"
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id"
ORDER BY "b"."id";
```

下面是假设的三本书，用于推导该查询的结果，不代表课堂库现有评分分布：

| 一本书的评分记录 | `joined_rows` | `rating_records` | `non_null_ratings` |
|---|---:|---:|---:|
| 没有记录 | 1 | 0 | 0 |
| 一条记录，评分为 NULL | 1 | 1 | 0 |
| 两条记录，评分为 `5、NULL` | 2 | 2 | 1 |

第一行的 1 来自左连接保留的补空行，不是一条真实评分。匹配成功的行中 `r.book_id` 一定有值，所以可用它数记录；`r.rating` 还可能为空，只适合数有效评分值。要表达“0 条评分记录”，不能只看 `COUNT(*)`，也不能把“有效评分为 0 条”理解为从未有过记录。

课堂源码连接 `books` 后输出 `title`，但只按 `book_id` 分组，利用了 SQLite 对非分组列的处理。要明确每组标题的来源，可把标题也列入 `GROUP BY`，或先按 `book_id` 聚合，再关联标题。先确定组代表哪本书，再决定能从这一组输出哪些字段。

### 8. 查询子句书写顺序

普通多表查询的书写顺序：

```text
SELECT → FROM → JOIN → ON → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT
```

逻辑阅读顺序：

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

这说明 `WHERE` 先筛输入行，`HAVING` 后筛组；`ORDER BY` 和 `LIMIT` 通常处理最终结果。逻辑阅读顺序用于解释结果，不是数据库实际执行顺序。

集合运算写在两个 `SELECT` 查询之间。要排序合并后的结果时，`ORDER BY` 通常放在整个组合查询末尾，而不是随便插入某一个分支中。

## 方法选择速查


### 1. 先读题四问

不要从“该写什么关键字”开始，先把题目翻译成结构信息：

```text
输出一行：
字段来源：
关联路径：
无匹配记录：
```

### 2. 选择主结构

```text
A. 只输出外层表字段，但条件来自另一张表
   ├─ 子查询最多一值 → = 子查询
   └─ 子查询是一列名单 → IN

B. 要同时输出多张表的字段 → JOIN
   ├─ 两边都必须匹配 → INNER JOIN
   ├─ 左边全部保留 → LEFT JOIN
   ├─ 右边全部保留 → RIGHT JOIN
   └─ 两边全部保留 → FULL JOIN

C. 多对多两侧都要输出 → 通过关联表 JOIN 两次

D. 比较两个列结构兼容的查询结果
   ├─ 都出现 → INTERSECT
   ├─ 合并并去重 → UNION
   ├─ 合并且保留重复 → UNION ALL
   └─ 左有右无 → EXCEPT

E. 多条输入收拢成每组一行 → GROUP BY
   └─ 条件依赖聚合结果 → HAVING
```

这些类别判断的是主结构；一个查询可以组合多种结构，例如先 `LEFT JOIN` 保留所有图书，再 `GROUP BY` 汇总评分。

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| `=` 子查询 vs `IN` | 子查询最多一行一列用 `=`；可能产生一列候选值用 `IN` |
| `IN` vs `JOIN` | 只判断外层值是否在名单中用 `IN`；要展示另一表字段用 `JOIN` |
| `INNER JOIN` vs `LEFT JOIN` | 不匹配记录不需要就用 `INNER JOIN`；左表记录必须全部保留用 `LEFT JOIN` |
| `JOIN` vs `UNION` | `JOIN` 按条件形成记录组合，可能改变行数；`UNION` 合并两份按列对齐的结果并去重 |
| `WHERE` vs `HAVING` | `WHERE` 筛选分组前的输入行；`HAVING` 筛选聚合后的组 |
| `COUNT(*)` vs `COUNT(column)` | `COUNT(*)` 数连接后的行；`COUNT(column)` 只数该列非空值 |
| `DISTINCT` vs 关系粒度 | 连接变多时先解释为什么重复；确需唯一名单且重复没有业务含义时才用 `DISTINCT` |

### 4. 两个完整决策样例

#### 样例 1：找出某作者写过的书

- 读题：一行是一本书；只输出图书字段；路径是 `authors → authored → books`。
- 推理：先找出该作者的 `book_id` 名单，再让外层 `books.id` 判断是否在名单中。
- 结论：主结构是 `IN` 子查询。若同时输出作者姓名，则改为通过 `authored` 连接两侧。

#### 样例 2：列出每本书的平均评分，没有评分的书也要出现

- 读题：一行是一本书的汇总；字段来自 `books` 和 `ratings`；路径是 `books.id = ratings.book_id`；无评分也要保留。
- 推理：从 `books` 出发保留左表记录，再把多条评分收拢成每本书一行。
- 结论：主结构是 `LEFT JOIN` 加 `GROUP BY`。若数评分条数，再区分 `COUNT(*)` 和 `COUNT("ratings"."rating")`。

## 来源

- [CS50 SQL · Week 1 官方视频](https://cs50.harvard.edu/sql/weeks/1/)
- [CS50 SQL · Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · CLI](https://www.sqlite.org/cli.html)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · JOIN 子句](https://www.sqlite.org/syntax/join-clause.html)
- [SQLite · 表达式与 IN](https://www.sqlite.org/lang_expr.html)
- [SQLite 3.39.0 发布说明](https://www.sqlite.org/releaselog/3_39_0.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
