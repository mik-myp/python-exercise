# Week 1 · Relating（关联）复习讲义

这份讲义用于看完 Week 1 视频后的复盘。主线是：从单表进入多表后，如何识别关系、用键建立联系，再选择子查询、`JOIN`、集合运算或分组汇总来组织结果。

| 课堂数据库 | 用来理解什么 |
|---|---|
| `longlist.db` | 图书、作者、译者、出版社、评分之间的关系；子查询、集合运算、分组 |
| `sea_lions.db` | 用很小的两张表观察 `JOIN` 如何配对记录 |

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
| 圆圈 + 竖线 + 乌鸦脚 | 1 或多 |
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

`authored` 一行表示“某位作者写了某本书”。数值相同的两个编号不代表同一个对象：`book_id = 1` 和 `author_id = 1` 分别指向图书表和作者表。

### 4. 子查询与 `IN`

子查询适合处理“我知道名称，但查询条件需要编号”的问题。先查出一个出版社编号，再把它用于外层条件：

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

`=` 只适合子查询最多返回一列一行。若候选值可能有多行，用 `IN` 判断外层值是否出现在一列名单中：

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

读法是从内向外：先定位作者编号，再找出该作者署名的图书编号，最后取出图书标题。使用 `NOT IN` 时尤其要检查子查询是否可能返回 `NULL`；名单含 `NULL` 时，未匹配行可能被排除。

### 5. `JOIN`：把两边字段配成结果

`JOIN` 不是把两张表“粘在一起”，而是按 `ON` 条件为可配对的记录生成组合。需要同时展示另一张表的字段时，通常用 `JOIN`。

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

#### `IN` 与 `JOIN` 的结果粒度

`IN` 回答“外层这条记录是否在候选名单中”，通常不会因为子查询里的重复编号而重复输出外层记录。`JOIN` 是在生成字段组合：若一本书有两位作者，通过 `authored` 连接后，这本书会出现两行，分别对应两位作者。

因此不要看到重复就立刻 `DISTINCT`。先问题目要的是图书名单、作者名单，还是作者与图书的关系；一行代表什么，比去掉重复本身更重要。

### 6. 集合运算：比较两个查询结果

集合运算的操作对象不是两张表，而是两个查询的结果集。两侧列数必须相同，对应类型也必须兼容。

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

`UNION` 去重比较的是整行。只选姓名时，同名作者和译者会被视为同一行；加上 `profession` 后，同一个姓名的作者身份和译者身份是两行不同结果。

### 7. `GROUP BY` 与 `HAVING`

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
HAVING "average_rating" >= 4.0;
```

`WHERE` 在分组前筛输入行；`HAVING` 在分组后筛组。左连接后计数还要区分“没有匹配”和“匹配值为空”：

```sql
SELECT "b"."id",
       COUNT("r"."rating") AS "non_null_ratings"
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id";
```

`COUNT("r.rating")` 只数非空评分；要数左表每一行，用 `COUNT(*)` 或按业务定义选择计数对象。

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
| `JOIN` vs `UNION` | `JOIN` 是左右拼列；`UNION` 是上下合并两个列结构兼容的结果集 |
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
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · JOIN 子句](https://www.sqlite.org/syntax/join-clause.html)
- [SQLite · 表达式与 IN](https://www.sqlite.org/lang_expr.html)
- [SQLite 3.39.0 发布说明](https://www.sqlite.org/releaselog/3_39_0.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
