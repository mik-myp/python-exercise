# Week 1 · Relating（关联）复习讲义

最近更新：2026-11-17

承接 [Week 0 的筛选、聚合与去重](../../week-0/notes/note.md)。顺读先看关系和键，再学子查询与连接，最后比较集合和分组。回查题目结构可到[方法选择速查](#方法选择速查)，不要按某个词直接套 SQL。

以下示例均用 SQLite；两个课堂库的获取方式见[源码说明](../lecture-source/README.md)。不要用 Week 0 的单表版 `longlist.db` 替代本周的多表版。

| 课堂数据库 | 用来理解什么 |
|---|---|
| `longlist.db` | 图书、作者、译者、出版社、评分之间的关系；子查询、集合运算、分组 |
| `sea_lions.db` | 用很小的两张表观察 `JOIN` 如何配对记录 |

打开多表数据库先运行 `.tables` 看有哪些表，再用 `.schema 表名` 查看字段和外键。ER 图表达设计意图，实际能查什么仍以 schema 为准。

## 课堂主线

### 1. 为什么需要分表

Week 0 的单表把书、作者、出版社、评分放在同一个结果里。只要同一作者、出版社或评分出现多次，非编号资料就会跟着重复。重复不只会让表格变长，还会让“修改一处资料”变成同时修改多行。

<a href="images/single-table-redundancy.jpg"><img src="images/single-table-redundancy.jpg" alt="单表中同一作者姓名随着多本图书重复出现" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

分表后也不能靠行号关联：第一行作者不一定写了第一行图书，插入、删除或排序都会破坏这种隐含顺序。关系必须建在有业务含义的键上。

### 2. 三种关系与 ER 图

判断关系时先问业务规则：“一个对象最多能对应几个另一类对象？”不要只看当前数据里恰好出现了几行。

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

多对多通常不能只靠两张表各放一个编号来表达。若 `books` 中直接放 `author_id`，一本书只能记录一位作者；若 `authors` 中直接放 `book_id`，一位作者只能记录一本书。正确做法是增加关联表，让一行表示一条关系。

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

**主键**标识本表中的一行；**外键**引用另一张表的主键，表示记录之间的联系。编号本身没有魔力：`books.publisher_id` 只是一个数字，它的含义来自它引用 `publishers.id`。

<a href="images/foreign-key-rating.jpg"><img src="images/foreign-key-rating.jpg" alt="官方课堂用图书与评分表示意外键如何建立一对多关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

官方课堂用图书与评分说明外键思想；本地 `longlist.db` 的实际字段是 `books.id` 与 `ratings.book_id`。一本书可以有多条评分，所以 `books` 到 `ratings` 是一对多。

先看编号，再查名称：

```sql
SELECT "id", "title", "publisher_id"
FROM "books"
LIMIT 5;
```

`publisher_id` 需要再到 `publishers.id` 中找对应记录。表达多对多时，中间表分别保存两侧主键：

<a href="images/authored-junction.jpg"><img src="images/authored-junction.jpg" alt="authored 关联表分别保存作者编号和图书编号，一行表示一条署名关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

`authored` 一行表示“某位作者写了某本书”。数值相同的两个编号不代表同一个对象：`book_id = 1` 和 `author_id = 1` 分别指向图书表和作者表。中间表会占用额外空间，但这是用结构表达多对多、减少非编号资料重复的代价；主键在本表内唯一，外键在子表内可以重复。编号是较稳定的抽象标识，通常不随意修改；若修改被引用编号，还必须处理关联表或外键动作。

### 4. 子查询与 `IN`

基本语法形态：

```text
WHERE 外层列 = (返回一行一列的子查询)
WHERE 外层列 IN (返回一列候选值的子查询)
```


子查询是放在另一条查询中的查询。先用一对多的出版社例子理解：内层提供一个出版社编号，外层用它筛图书。下面沿用课堂样本中该名称只对应一个出版社的前提；名称列没有唯一约束，换数据后要重新确认。

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

`=` 需要的是一个值：子查询只选一列，并应能保证至多一行。SQLite 在没有行时取 `NULL`，多行时取首行；不能靠它自动替你解决重名，许多其他数据库还会直接报错。

#### 从一个作者到一列图书编号

多对多查询多了一步。先分开看各步在提供什么：

```sql
SELECT "id" FROM "authors" WHERE "name" = 'Fernanda Melchor';
SELECT "book_id" FROM "authored" WHERE "author_id" = 24;
```

本地课堂样本的第一步返回作者编号 `24`，第二步返回图书编号 `14`、`48`（未排序时不保证顺序）。外层要判断一本书是否在这份名单中，所以使用 `IN`：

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

结果是 `Hurricane Season`、`Paradais`，一行仍是一本书。内层提供一个作者编号，中层提供一列图书编号，外层返回标题；按这个依赖关系读查询，不代表数据库必定逐层执行这些步骤。

这里最内层用 `=`，依赖**样本中该姓名只匹配一人**，不是因为姓名天然唯一。若题意要找特定作者，先辨认具体 ID；若题意包含所有同名作者，中层要改为 `author_id IN (...)`。课堂源码最后的嵌套 `IN` 就是多位作者的情形。

`NOT IN` 还要检查名单是否含 `NULL`：含空值时，未匹配值的判断可能为未知，因而被 `WHERE` 排除。

### 5. `JOIN`：把两边字段配成结果

基本语法形态：

```text
SELECT 输出列
FROM 左表
[INNER | LEFT | RIGHT | FULL] JOIN 右表
    ON 连接条件
[WHERE 筛选条件];
```


`JOIN` 不是把两张表“粘在一起”，而是按 `ON` 条件为可配对的记录生成组合。需要同时展示另一张表的字段时，通常用 `JOIN`。第一个 `JOIN` 的左侧是 `FROM` 的表，右侧是新连接的表；后续 `JOIN` 的左侧是前面已经形成的结果，右侧仍是新表。查询产生的连接结果只是当前结果集，默认不会保存成新表。

<a href="images/sea-lions-tables.jpg"><img src="images/sea-lions-tables.jpg" alt="海狮表和迁徙表通过相同编号建立联系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

```sql
SELECT "sea_lions"."name",
       "migrations"."distance",
       "migrations"."days"
FROM "sea_lions"
INNER JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

`INNER JOIN` 只保留两边都能匹配的组合。若一侧可能没有匹配记录，要选择外连接：

| 连接方式 | 保留哪些记录 |
|---|---|
| `INNER JOIN` / `JOIN` | 两边匹配的组合 |
| `LEFT JOIN` | 匹配组合 + 左表未匹配记录 |
| `RIGHT JOIN` | 匹配组合 + 右表未匹配记录 |
| `FULL JOIN` | 两边全部记录 |

`RIGHT JOIN` 和 `FULL JOIN` 需要 SQLite 3.39.0 及以上；不同可视化客户端内嵌的 SQLite 引擎版本可能不同，语法报错时先确认版本。

在课堂的 `sea_lions` 数据中，`sea_lions` 有 6 行，`migrations` 有 8 行，两边共有 5 个相同编号；因此四种连接分别得到 5、6、8、9 行。这个例子的价值不是背行数，而是看见“匹配组合”和“未匹配补空”的来源。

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

第一条查询仍保留左侧海狮；第二条查询会把补出来的 `NULL` 距离也筛掉。`NATURAL JOIN` 会按全部同名列自动匹配，schema 变化可能改变含义；明确关系时优先写 `JOIN ... ON ...`。

要找没有对应迁徙记录的海狮，用 `LEFT JOIN` 保留左表，再检查右表用于匹配的非空键 `IS NULL`。不要改查可空的 `distance`，否则“有迁徙记录但距离缺失”也会被选中。多表查询结果不符时，先保留一对多两边的编号，每次加一段连接，对照哪一步新增组合或丢掉未匹配行。

同一张表也可以扮演连接的两侧。[自连接示例](../practice/01-join-and-subquery/examples.md#示例-2把同一学生的两条选课记录配成一行)给选课表起两个别名，两侧各筛一门课，再按学生编号配对。若题目要配对同一组里的不同成员，才要另判断是否排除自己、是否只保留每对的一种顺序。

#### `IN` 与 `JOIN` 的结果粒度

`IN` 回答“外层这条记录是否在候选名单中”，子查询的重复编号不会增加外层行，也不会替外层结果去重。`JOIN` 生成字段组合：若一本书有两位作者，通过 `authored` 连接后，这本书会出现两行，分别对应两位作者。

因此不要看到重复就立刻 `DISTINCT`。先问题目要的是图书名单、作者名单，还是作者与图书的关系；一行代表什么，比去掉重复本身更重要。

### 6. 集合运算：比较两个查询结果

基本语法形态：

```text
SELECT ...
[UNION | UNION ALL | INTERSECT | EXCEPT]
SELECT ...;
```


集合运算比较两个查询的结果集，按列的位置对齐；两侧列数必须相同。SQLite 不要求对应列预先声明相同类型，也不会为集合比较统一做类型转换；设计查询时仍应让每列表达同一种信息，不能把人物编号和书名凑在同一列。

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

`UNION` 去重比较的是整行。只选姓名时，同名作者和译者会被视为同一行；加上 `profession` 后，同一个姓名的作者身份和译者身份是两行不同结果。多个结果集也可以连续使用多个集合运算符，但每个结果集仍必须满足列数和类型兼容；多个运算符的优先级在 SQLite 中按出现顺序从左到右计算（标准 SQL 则给 `INTERSECT` 更高优先级），多个运算符混合时先看数据库方言再读结果。

### 7. `GROUP BY` 与 `HAVING`

基本语法形态：

```text
SELECT 分组列或聚合结果
FROM 表
[WHERE 分组前条件]
GROUP BY 分组列
[HAVING 聚合后条件];
```


分组前先确认结果粒度：一行代表一本书的评分汇总，还是一条具体评分？`GROUP BY` 把输入按指定列分组，聚合函数在每组内计算：

```sql
SELECT "book_id",
       COUNT("rating") AS "rating_count",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id";
```

`HAVING` 按聚合后的结果筛选组：

```sql
SELECT "book_id",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id"
HAVING "average_rating" >= 4.0
ORDER BY "average_rating" DESC;
```

本例按舍入后的展示值筛选，且使用 SQLite 支持的 `HAVING` 别名。若题意要求按未舍入的均值比较，把条件写成 `HAVING AVG("rating") >= 4.0`；若迁移时要保留舍入口径，可在 `HAVING` 中直接写同一个舍入表达式。

`ORDER BY` 可在分组和 `HAVING` 之后排序最终结果。`WHERE` 在分组前筛输入行；`HAVING` 在分组后筛组。左连接后计数还要区分“没有匹配”和“匹配值为空”：

```sql
SELECT "b"."id",
       COUNT("r"."rating") AS "non_null_ratings"
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id";
```

`COUNT("r"."rating")` 只数非空评分；要数实际匹配的评分记录，可数右侧的非空匹配键 `COUNT("r"."book_id")`。`COUNT(*)` 数连接成的行：无匹配时也会数到一条补空行，多条匹配则数到多行。课堂源码连接 `books` 后输出 `title` 却只按 `book_id` 分组；SQLite 可从组内选非分组列的值。为使列与分组的关系明确，并兼顾其他数据库，可把标题也加入 `GROUP BY`，或先按评分表的 `book_id` 聚合再关联标题。

### 8. 查询子句书写顺序

普通多表查询的书写顺序：

```text
SELECT → FROM → JOIN → ON → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT
```

逻辑阅读顺序：

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

这说明 `WHERE` 先筛输入行，`HAVING` 后筛组；`ORDER BY` 和 `LIMIT` 通常处理最终结果。逻辑阅读顺序不是数据库实际执行顺序。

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
