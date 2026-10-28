# Week 1 · Relating（关联）

## 本周问题与成果

Week 0 的单表 `longlist` 把书、作者、出版社、评分都放在一张表里。当同一作者或出版社出现多次，姓名等资料也跟着重复；分表后，又必须用有业务含义的编号重新建立联系。

本周解决三个问题：

1. 如何读懂实体、关系和 ER 图中的数量限制。
2. 如何用主键、外键、子查询、`IN` 和 `JOIN` 把多表数据重新组合。
3. 如何用集合运算和 `GROUP BY` 比较或汇总查询结果。

**不能靠行的位置关联**：第一行作者不一定写了第一行图书，必须匹配有明确含义的字段。

<a href="images/single-table-redundancy.jpg"><img src="images/single-table-redundancy.jpg" alt="单表中同一作者姓名随着多本图书重复出现，示例中的 Olga Tokarczuk 对应两本书" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 数据库 | 内容 | 使用场景 |
|---|---|---|
| [longlist.db](../lecture-source/longlist.db) | 图书、作者、出版社、译者、评分及关联表 | 子查询、集合、分组、图书关联 |
| [sea_lions.db](../lecture-source/sea_lions.db) | 海狮与迁徙记录 | 用小数据对比连接方式 |

```sh
cd sql-exercise/cs50-sql/week-1/lecture-source
sqlite3 -readonly longlist.db
```

```text
.headers on
.mode column
.tables
.schema books
.schema authored
```

本周 `longlist.db` 是多表版，与 Week 0 的单表版不同。常用事实：

| 表 | 一行代表什么 | 关键字段 |
|---|---|---|
| `books` | 一本书 | `id`、`title`、`publisher_id`、`year` |
| `authors` / `publishers` / `translators` | 一位作者 / 一家出版社 / 一位译者 | `id`、姓名或出版社名 |
| `authored` / `translated` | 一条作者—书 / 译者—书关系 | 双方编号 |
| `ratings` | 一条评分 | `book_id`、`rating` |

`books.year` 是入围年份；`ratings` 每行是一条独立评分。重新统计评分时，不能把 Week 0 的现成分数与本周数据混用。

## 课堂检查点

| 检查点 | 源码 / 数据 | 必须观察到什么 |
|---|---|---|
| 读懂关系和 ER 图 | `longlist.db` schema | 实体、键、关联表如何对应 |
| 子查询提供一个值 | [nested.sql](../lecture-source/nested.sql) | 先查编号，再用于外层查询 |
| `IN` 匹配一列名单 | [nested.sql](../lecture-source/nested.sql) | 从单个候选值扩展到多个值 |
| 比较不同 `JOIN` | [joins.sql](../lecture-source/joins.sql) / `sea_lions.db` | 匹配、未匹配与行数变化 |
| 集合运算 | [sets.sql](../lecture-source/sets.sql) | 比较两个查询的整行结果 |
| 分组聚合 | [groups.sql](../lecture-source/groups.sql) | 多条评分按图书收拢成每组一行 |

`nested.sql`、`sets.sql`、`groups.sql` 使用图书库；只有 `joins.sql` 使用海狮库。官方 `sets.sql` 中有一个多余分号，合作译者示例最后用 `=` 连接可能返回多行的子查询；本笔记使用完整集合查询和 `IN`。

## 核心概念

### 关系与 ER 图

先回答“一个对象能对应几个另一类对象”。关系描述业务规则，不是当前数据里恰好出现几行：

| 关系 | 含义 | 图书库例子 |
|---|---|---|
| 一对一 | 双方各至多一个 | 假设每本书只有一个当前版本记录 |
| 一对多 | 一侧可对应多个另一侧 | 一家出版社可有多本书 |
| 多对多 | 双侧都可对应多个 | 作者与书、译者与书 |

多对多不能只靠两张表的两个编号列表达，否则同一作者写多本书、一本书有多个作者时会产生重复或不完整信息。通常增加关联表，让一行表示一条关系。

<a href="images/many-to-many.png"><img src="images/many-to-many.png" alt="多对多示意：作者可以创作多本书，图书也可以由多位作者合著" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：两侧实体都可以对应另一侧的多条记录；读图重点是业务允许的数量，而不是当前表中恰好出现的行数。

ER 图（实体关系图）把这些决策画出来。乌鸦脚符号用线端标记最少、最多数量：

| 符号 | 含义 |
|---|---|
| 圆圈 | 0 |
| 竖线 | 1 |
| 乌鸦脚 | 多 |
| 圆圈 + 竖线 + 乌鸦脚 | 1 或多 |
| 圆圈 + 乌鸦脚 | 0 或多 |

<a href="images/crow-foot-symbols.png"><img src="images/crow-foot-symbols.png" alt="乌鸦脚的基本符号：圆圈表示零，竖线表示一，分叉表示多" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

<a href="images/longlist-er.png"><img src="images/longlist-er.png" alt="图书数据库的 ER 图：作者、出版社、译者、图书和评分之间的关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

ER 图表达设计意图；实际约束看 `.schema`。

### 键与关联表

**主键**标识本表一行；**外键**引用另一张表的主键，表达记录之间的联系：

```sql
SELECT "id", "title", "publisher_id"
FROM "books"
LIMIT 5;
```

`books.publisher_id` 本身只是一个编号。要得到出版社名称，必须到 `publishers.id` 中找对应记录。

通过关联表找作者与书时，不能直接写 `books.id = authors.id`：

```sql
SELECT "b"."title", "a"."name"
FROM "books" AS "b"
JOIN "authored" AS "ar" ON "ar"."book_id" = "b"."id"
JOIN "authors" AS "a" ON "a"."id" = "ar"."author_id";
```

`authored` 的每一行是一条署名关系。若一本书有多位作者，该书会在结果中出现多行；这不是错误，而是连接后的粒度。

<a href="images/authored-junction.jpg"><img src="images/authored-junction.jpg" alt="authored 关联表分别保存作者和图书的标识符，用于表达多对多关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：两个编号分别指向作者表和图书表；数值相同不代表是同一个对象，含义由列名和外键引用决定。

### 子查询与 `IN`

子查询可以先求出一个编号，再把它用于外层条件：

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

`=` 只适合子查询最多返回一列一行。若可能返回多个候选值，用 `IN`：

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

`IN` 判断外层值是否出现在一列名单中。若名单含 `NULL`，未匹配值也可能被排除；使用 `NOT IN` 时尤其要检查空值。

### JOIN：按条件配对记录

`JOIN` 把满足条件的记录配成一行。`ON` 写匹配条件，`表名.列名` 明确来源：

```sql
SELECT "sea_lions"."name",
       "migrations"."distance",
       "migrations"."days"
FROM "sea_lions"
INNER JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

先切换数据库：

```sh
sqlite3 -readonly sea_lions.db
```

<a href="images/sea-lions-tables.jpg"><img src="images/sea-lions-tables.jpg" alt="海狮数据库两张表：sea_lions 记录海狮资料，migrations 记录迁徙信息，id 用于匹配" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

当前数据中 `sea_lions` 有 6 行，`migrations` 有 8 行，两边共有 5 个相同编号：

| 连接方式 | 保留哪些记录 | 当前行数 |
|---|---|---:|
| `INNER JOIN` / `JOIN` | 两边匹配的组合 | 5 |
| `LEFT JOIN` | 匹配组合 + 左表未匹配 | 6 |
| `RIGHT JOIN` | 匹配组合 + 右表未匹配 | 8 |
| `FULL JOIN` | 两边全部记录 | 9 |

`RIGHT JOIN`、`FULL JOIN` 需要 SQLite 3.39.0 及以上；不同工具连接引擎可能不同。

`NATURAL JOIN` 按全部同名列自动匹配：

```sql
SELECT *
FROM "sea_lions"
NATURAL JOIN "migrations";
```

当前只共同拥有 `id`，因此等价于按 `id` 连接。但新增同名列会改变条件；明确关系时优先写 `JOIN ... ON ...`。

外连接中，条件写在 `ON` 还是 `WHERE` 不同：

```sql
-- 保留全部海狮；不满足距离条件的右侧补 NULL
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
   AND "migrations"."distance" > 1500;

-- 先连接，再筛掉距离不大于 1500 或距离为 NULL 的结果
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
WHERE "migrations"."distance" > 1500;
```

第一条仍保留左侧记录；第二条会把补空行也排除。

### `IN` 与 `JOIN` 的分工

- `IN`：外层行是否是某个候选名单的一员，通常不因子查询重复值而重复输出。
- `JOIN`：把两边字段配成结果组合；一对多关系会让匹配组合重复。

只要作者名单时，可对编号和姓名 `DISTINCT`；需要评分明细时，必须保留匹配后的每一行。

### 集合运算

集合运算比较两个查询的结果集，两侧列数和对应类型必须兼容：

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

以下三张集合图用作者与译者名单示意。阴影区域就是对应运算保留的行，空白区域被排除：

<a href="images/sets-intersection.png"><img src="images/sets-intersection.png" alt="作者与译者集合的重合区域，表示同时出现在两边的姓名" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：交集只保留两个集合重叠的姓名。

<a href="images/sets-union.png"><img src="images/sets-union.png" alt="作者和译者两个集合的全部区域，包含重合部分" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：并集把两个名单合在一起；不写 `ALL` 时，重合姓名只保留一行。

<a href="images/sets-difference.png"><img src="images/sets-difference.png" alt="作者集合中去掉与译者重合的部分，保留只在作者表中出现的姓名" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：差集从左边集合中去掉也出现在右边集合的姓名，方向不能随便互换。

`UNION` 去重比较的是整行；加上 `profession` 后，同名作者和译者会变成两行不同结果。

### `GROUP BY` 与 `HAVING`

`GROUP BY` 把输入按指定列分组，聚合函数在每组内计算：

```sql
SELECT "book_id",
       COUNT("rating") AS "rating_count",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id";
```

一行是一本书的评分汇总，不再是一条评分。`HAVING` 按聚合后的结果筛选组：

```sql
SELECT "book_id",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id"
HAVING "average_rating" >= 4.0;
```

`WHERE` 在分组前筛输入行；`HAVING` 在分组后筛组。别名能否在 `HAVING` 中使用取决于 DBMS；迁移时可用表达式或 `CTE` 明确中间结果。

左连接后计数要区分“没有匹配”和“匹配值为空”：

```sql
SELECT "b"."id",
       COUNT("r"."rating") AS "non_null_ratings"
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id";
```

`COUNT("r.rating")` 只数非空评分；要数左表每一行，应使用 `COUNT(*)` 或按业务选择其他计数方式。

## 预期错误与运行提醒

- 图书库和海狮库不能互换；`joins.sql` 前必须切换数据库。
- 本周源码均为只读查询，可重复运行。
- `=` 子查询只适合单值；多值名单用 `IN`。
- `NOT IN` 遇到 `NULL` 可能排除所有未匹配值。
- 一对多连接会放大行数；先确认结果粒度，再决定是否去重。
- `NATURAL JOIN` 的条件来自全部同名列，schema 变化会改变语义。
- `RIGHT JOIN`、`FULL JOIN` 有 SQLite 版本要求。
- `HAVING` 不是语法更高级的 `WHERE`；二者作用阶段不同。

## 跨周连接

- Week 0 的单表查询在这里拆成实体和关系。
- Week 2 将从“读懂关系”进入“设计表结构、类型和约束”。
- 子查询和连接在 Week 4 视图、Week 5 查询计划中继续复用。
- 集合与分组的思维也适用于后续 MySQL / PostgreSQL，但需核对方言行为。

## 复习自测

### 闭卷问题

1. 一对一、一对多、多对多分别适合什么业务事实？
2. 乌鸦脚符号中的圆圈、竖线、分叉分别表达什么数量？
3. 主键和外键分别解决什么问题？
4. 为什么不能直接用 `books.id = authors.id` 表示作者与书的关系？
5. 什么时候用 `=` 子查询，什么时候必须用 `IN`？
6. `JOIN` 与 `IN` 在结果粒度上有什么差别？
7. `INNER JOIN`、`LEFT JOIN`、`RIGHT JOIN`、`FULL JOIN` 分别保留哪些记录？
8. `NATURAL JOIN` 的风险是什么？
9. 外连接中条件写在 `ON` 和 `WHERE` 为什么可能不同？
10. `UNION` 与 `UNION ALL` 的差别是什么？
11. `WHERE` 与 `HAVING` 的分工是什么？
12. 左连接后 `COUNT(*)` 和 `COUNT(右表列)` 有什么差别？

### 运行观察题

1. 在 `sea_lions.db` 中依次运行内、左、右、全连接，记录 5、6、8、9 行结果并解释来源。
2. 在 `longlist.db` 中统计 `authored` 的行数，再按 `book_id` 分组，确认当前数据是否存在多作者图书；即使没有，也解释 schema 为什么仍表达多对多。
3. 分别运行 `INTERSECT`、`UNION`、`EXCEPT` 的作者 / 译者姓名示例，说明 `UNION` 去重比较的整行是什么。
4. 找出一本评分多于一条的书，比较明细查询和 `GROUP BY` 后的一行。

## 官方资料与许可

本文依据 CS50 / Harvard University 的课程笔记与源码进行中文整理，复用部分查询和插图，并补充理解当前主题所需的 SQLite 语义。本文保留官方主线和课堂源码路径，压缩课程叙事和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。
- 署名与许可：课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL · Week 1 官方视频](https://cs50.harvard.edu/sql/weeks/1/)
- [CS50 SQL · Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)
- [SQLite · SELECT](https://www.sqlite.org/lang_select.html)
- [SQLite · JOIN 子句与连接顺序](https://www.sqlite.org/syntax/join-clause.html)
- [SQLite · 外连接支持](https://www.sqlite.org/releaselog/3_39_0.html)
- [SQLite · 表达式与 IN](https://www.sqlite.org/lang_expr.html)
