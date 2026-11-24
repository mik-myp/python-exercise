# Week 1 · Relating（关联）

最近更新：2026-11-23

数据拆成多张表后，怎样把分散的记录重新拼回想要的“一行”？本周从关系模型与主外键出发，对照子查询、`JOIN`、集合运算与 `GROUP BY`。

> **前置与准备**：先掌握 [Week 0 单表查询与聚合](../../week-0/notes/note.md)；做题回查见 [方法选择速查](#方法选择速查)。课堂库获取见 [源码说明](../lecture-source/README.md)，注意不要拿 Week 0 的单表版 `longlist.db` 替代本周多表版。

| 课堂数据库 | 核心用途 |
|---|---|
| `longlist.db`（多表版） | 图书、作者、译者、出版社、评分的关系；子查询、集合运算、分组 |
| `sea_lions.db` | 两张极小表，直观观察各类 `JOIN` 如何配对与补空 |

打开多表库先跑 `.tables` 和 `.schema 表名`——ER 图表达设计意图，实际字段与外键始终以 schema 为准。

---

## 1. 为什么需要分表

单表把书、作者、出版社堆在一起时，同一作者名会随多本书反复出现。后续改名必须找出并更新多行，漏改一行就会产生数据不一致。

<a href="images/single-table-redundancy.jpg"><img src="images/single-table-redundancy.jpg" alt="单表中同一作者姓名随着多本图书重复出现" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

分表把“一位作者”“一本书”各自单独存放，再用**键**建立联系。绝不能靠行号位置关联——插入、删除或排序随时会改变显示顺序。

---

## 2. 三种关系与 ER 图

判断关系看**业务规则**（“一个对象最多对应几个另一类对象？”），而不是看当前表里碰巧有几条数据——空表一样可以是一对多。

| 关系 | 业务含义 | 图书库示例 |
|---|---|---|
| 一对一（1:1） | 双方各至多对应一个 | 一本书仅对应一条当前版本记录 |
| 一对多（1:N） | 一侧可对应多个另一侧 | 一家出版社可出版多本书 |
| 多对多（M:N） | 双方都可对应多个 | 一位作者写多本书，一本书也可有多位作者 |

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

**为什么多对多必须加关联表？** `books` 里直接放 `author_id`，一本书只能记 1 位作者；`authors` 里放 `book_id`，一位作者只能记 1 本书。拆出关联表后，关联表的一行专门表达“一条关系”，实体资料仍留在各自表中。

ER 图用**乌鸦脚（Crow's Foot）**标明两端基数：

| 符号 | 含义 |
|---|---|
| 圆圈 `O` | 0 |
| 竖线 `\|` | 1 |
| 乌鸦脚 `<` | 多 |
| 竖线 + 乌鸦脚 | 1 或多 |
| 圆圈 + 乌鸦脚 | 0 或多 |

<a href="images/crow-foot-symbols.png"><img src="images/crow-foot-symbols.png" alt="乌鸦脚符号中圆圈、竖线和分叉对应的数量" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

<a href="images/longlist-er.png"><img src="images/longlist-er.png" alt="longlist 数据库中作者、出版社、译者、图书与评分的 ER 图" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

读图顺序：先找实体和动词，再看两端数量。上图中“出版社—出版—图书”是 1:N，“作者—写—图书”和“译者—翻译—图书”都是 M:N。

---

## 3. 主键、外键与关联表

- **主键（Primary Key）**：在本表内唯一标识一行。
- **外键（Foreign Key）**：引用另一张表的主键，在本表（子表）内可以重复。

<a href="images/foreign-key-rating.jpg"><img src="images/foreign-key-rating.jpg" alt="官方课堂用图书与评分表示意外键如何建立一对多关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

课堂图示用图书与评分说明一对多外键思想；本地 `longlist.db` 实际字段为 `books.id` 与 `ratings.book_id`。看一眼 `books` 里的外键：

```sql
-- publisher_id 只是编号，必须对照 publishers.id 才知道是哪家出版社
SELECT "id", "title", "publisher_id"
FROM "books"
LIMIT 5;
```

多对多场景由**关联表**同时持有两侧外键。例如 `authored` 的一行表示“某位作者写了某本书”：

<a href="images/authored-junction.jpg"><img src="images/authored-junction.jpg" alt="authored 关联表分别保存作者编号和图书编号，一行表示一条署名关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

**两个关键认知**：

- **同数字不等于同对象**：`book_id = 1` 和 `author_id = 1` 指向完全不同的表，数值碰巧相同没有任何隐含联系。
- **编号贵在稳定**：主键作为抽象 ID 通常不随意改动；一旦修改被引用主键，必须同步处理关联表或配置外键动作。

---

## 4. 子查询与 `IN`

子查询把一条 `SELECT` 嵌套进外层条件，先算出候选值，再给外层筛行。

### 标量子查询（`=`）：一对多

内层把出版社名称转成单个编号，外层用 `=` 匹配图书：

```sql
SELECT "title"
FROM "books"
WHERE "publisher_id" = (
    SELECT "id"
    FROM "publishers"
    WHERE "publisher" = 'Fitzcarraldo Editions'
);
```

**核心坑点**：`=` 要求内层**至多返回 1 行 1 列**。这里能用 `=` 是因为课堂样本没有重名出版社，而非名称列有唯一约束。SQLite 在子查询无行时得 `NULL`、多行时静默取首行——**不要依赖这个方言行为**，许多数据库遇多行会直接报错。

### 成员资格（`IN`）：多对多与多位作者

沿 `authors → authored → books` 找一位作者写过的书，先拆开看中层输出：

```sql
-- 第 1 步：查作者编号 -> 24
SELECT "id" FROM "authors" WHERE "name" = 'Fernanda Melchor';

-- 第 2 步：查图书编号名单 -> 14, 48（未排序时不保证顺序）
SELECT "book_id" FROM "authored" WHERE "author_id" = 24;
```

中层返回的是**一列候选值**，外层必须改用 `IN`：

```sql
-- 返回 Hurricane Season、Paradais，结果粒度仍是“一行一本书”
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

一旦条件涉及**多位作者**（或可能存在**同名作者**），内层也会返回多行，此时必须嵌套使用 `IN`（见课堂源码 `nested.sql`）：

```sql
SELECT "title"
FROM "books"
WHERE "id" IN (
    SELECT "book_id"
    FROM "authored"
    WHERE "author_id" IN (
        SELECT "id"
        FROM "authors"
        WHERE "name" IN ('Fernanda Melchor', 'Annie Ernaux')
    )
);
```

> 用 `=` 还是 `IN`，只看子查询产出**单值**还是**名单**。`IN` 只判断成员资格，不会把中层重复编号扩成外层多行；按依赖从内到外读语句，不代表引擎必定逐层执行。

### `NOT IN` 遇 `NULL` 为什么容易漏行？

`NOT IN` 本质上是“和名单里**每一个**值都不相等”。只要候选名单里混进一个 `NULL`，没命中的待测值与 `NULL` 比较会得到**未知**，整行就会被 `WHERE` 静默过滤掉（下表为假设值）：

| 待判断值与候选名单 | `IN` | `NOT IN` | `WHERE` 遇 `NOT IN` |
|---|---|---|---|
| `5` vs `(2, 3)` | 假 | 真 | 保留 |
| `5` vs `(2, NULL)` | 未知 | **未知** | **丢弃（容易漏行！）** |
| `2` vs `(2, NULL)` | 真 | 假 | 丢弃（已明确命中） |
| `5` vs 空名单 | 假 | 真 | 保留 |

**开发底线**：写 `NOT IN` 前务必确认候选列不会出现 `NULL`（或在内层显式加 `WHERE col IS NOT NULL`）。

---

## 5. `JOIN`：把两边字段配成结果

子查询只能输出外层表字段；需要**同时展示两张表的列**时，用 `JOIN` 按 `ON` 条件把两边记录配成一行。

<a href="images/sea-lions-tables.jpg"><img src="images/sea-lions-tables.jpg" alt="海狮表和迁徙表通过相同编号建立联系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

```sql
SELECT "sea_lions"."name",
       "migrations"."distance",
       "migrations"."days"
FROM "sea_lions"
INNER JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id";
```

首次连接时，左表是 `FROM` 后的表，右表是 `JOIN` 后的表；继续连接第 3 张表时，前面生成的组合结果就成为新的左侧。连接只产生本次查询结果，不会自动落盘成新表。

### 四种连接与样本行数推导

| 连接方式 | 保留哪些记录 |
|---|---|
| `INNER JOIN`（可简写 `JOIN`） | 两边匹配成功的组合 |
| `LEFT JOIN` | 匹配组合 + 左表未匹配行（右侧补 `NULL`） |
| `RIGHT JOIN` | 匹配组合 + 右表未匹配行（左侧补 `NULL`） |
| `FULL JOIN` | 两边全部记录（互不匹配的各自补 `NULL`） |

> **版本前提**：`RIGHT JOIN` 和 `FULL JOIN` 需要 **SQLite 3.39.0+**。不同图形客户端内嵌的 SQLite 版本不一，遇语法报错先查版本号。

课堂 `sea_lions.db` 中，左表 6 行、右表 8 行、双方按 `id` 一一匹配 5 对：

| 连接方式 | 本例行数推导 |
|---|---|
| `INNER JOIN` | 5 对匹配 = **5 行** |
| `LEFT JOIN` | 5 对匹配 + 左侧 1 条未匹配 = **6 行** |
| `RIGHT JOIN` | 5 对匹配 + 右侧 3 条未匹配 = **8 行** |
| `FULL JOIN` | 5 对匹配 + 两侧共 4 条未匹配 = **9 行** |

**注意**：以上数字只在“一对一匹配”下成立。如果是一对多连接，左侧 1 行会被右侧多行**拉宽成多行**——先确认匹配基数，再决定如何看待行数增加。

### 外连接关键陷阱：条件放 `ON` vs 放 `WHERE`

在 `LEFT JOIN` 里，把针对右表的筛选条件从 `ON` 挪到 `WHERE`，语义会彻底反转：

```sql
-- 放 ON：先只匹配距离 > 1500 的迁徙记录；没匹配上的海狮仍保留，右侧补 NULL
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
   AND "migrations"."distance" > 1500;

-- 放 WHERE：先做完左连接，再用 WHERE 过滤；右侧补出的 NULL 通不过 > 1500，未匹配海狮全部消失！
SELECT "sea_lions"."name", "migrations"."distance"
FROM "sea_lions"
LEFT JOIN "migrations"
    ON "migrations"."id" = "sea_lions"."id"
WHERE "migrations"."distance" > 1500;
```

- **放 `ON`**：表达“列出**全部海狮**，只带出合格的迁徙记录”。
- **放 `WHERE`**：实际退化成内连接，只留下“有合格迁徙记录的海狮”。

### 实用技巧与避坑

- **反连接（找左表无匹配的行）**：用 `LEFT JOIN` 后检查**右表非空连接键 `IS NULL`**（如 `"migrations"."id" IS NULL`）。不要检查可空业务列（如 `distance`），否则“有记录但距离缺失”会被误判成无记录。
- **慎用 `NATURAL JOIN`**：它按两表全部同名列自动匹配，表结构一旦加了同名列（如 `created_at`），连接条件会静默改变；老实写 `JOIN ... ON ...` 最安全。
- **自连接**：同一张表起两个别名自己连自己（见 [自连接示例](../practice/01-join-and-subquery/examples.md#示例-2把同一学生的两条选课记录配成一行)）。若是同组内两两配对不同成员，还需另判断是否排除自己（`a.id != b.id`）以及是否只保留一种顺序（`a.id < b.id`）。
- **排错与粒度**：多表连接结果行数异常时，先带出两端主外键逐步加连接定位哪一步扩行或丢行；不要只因为行变多了就随手套 `DISTINCT`。

---

## 6. 集合运算：比较两个查询结果

集合运算纵向合并或比较两个 `SELECT` 结果集，要求**列数相同、按位置对齐**。SQLite 虽不强制列类型一致也不会统一转型，但同一列必须表达相同业务含义（不能把编号和书名拼成一列）。

| 运算 | 结果 |
|---|---|
| `INTERSECT` | 两边都出现的行（交集） |
| `UNION` | 合并并去重（并集） |
| `UNION ALL` | 合并且保留重复 |
| `EXCEPT` | 左边有、右边没有的行（差集） |

```sql
-- 既是作者又是译者的人
SELECT "name" FROM "translators"
INTERSECT
SELECT "name" FROM "authors";

-- 合并作者和译者并标注身份（加了 profession 列后，双身份的人会变成两行）
SELECT 'author' AS "profession", "name" FROM "authors"
UNION
SELECT 'translator' AS "profession", "name" FROM "translators";

-- 只做过作者、没做过译者的人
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

### 集合运算 + 子查询：查两位译者共同翻译的书

课堂源码 `sets.sql` 演示了更严谨的用法：先分别查两位译者的 `book_id`，再用 `INTERSECT` 求交集，最后回查书名（用 `book_id` 比直接按姓名求交集更稳）：

```sql
SELECT "title"
FROM "books"
WHERE "id" IN (
    SELECT "book_id" FROM "translated"
    WHERE "translator_id" = (SELECT "id" FROM "translators" WHERE "name" = 'Sophie Hughes')
    INTERSECT
    SELECT "book_id" FROM "translated"
    WHERE "translator_id" = (SELECT "id" FROM "translators" WHERE "name" = 'Margaret Jull Costa')
);
```

**两个方言与细节提醒**：

- **`UNION` 按整行去重**：只选 `"name"` 时同名作者/译者合为 1 行；加上 `'author'` / `'translator'` 标识列后整行不同，会保留 2 行。
- **多集合运算符优先级**：SQLite 按出现顺序**从左到右**计算，而标准 SQL 给 `INTERSECT` 更高优先级；混用时先确认方言或拆分子查询。

---

## 7. `GROUP BY` 与 `HAVING`

`GROUP BY` 按指定列把明细行折叠成“每组一行”，聚合函数随后在各组内分别计算；`HAVING` 负责在**聚合完成后**筛选组，`ORDER BY` 最后排序。

```sql
-- 每本书的评分数与平均分
SELECT "book_id",
       COUNT("rating") AS "rating_count",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id";

-- 只保留舍入后平均分 >= 4.0 的书，并按高分在前排序
SELECT "book_id",
       ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
GROUP BY "book_id"
HAVING "average_rating" >= 4.0
ORDER BY "average_rating" DESC;
```

**`HAVING` 的两个易踩点**：

- **舍入口径差异**：上面 `HAVING "average_rating" >= 4.0` 比较的是**舍入后的展示值**（例如 `3.996` 舍入成 `4.0` 会通过）。若题意要求按原始均值筛，须写 `HAVING AVG("rating") >= 4.0`。
- **别名支持依赖方言**：SQLite 允许在 `HAVING` 中引用 `SELECT` 别名；跨库迁移时直接重复聚合表达式更通用。

### `LEFT JOIN` 后三种 `COUNT` 的区别

要保留**没有评分的书**再统计评分条数时，`COUNT(*)`、`COUNT("r"."book_id")`、`COUNT("r"."rating")` 代表三种完全不同的口径：

```sql
SELECT "b"."id",
       COUNT(*) AS "joined_rows",             -- 连接后的行数（含左连接补空行）
       COUNT("r"."book_id") AS "rating_records", -- 匹配到的评分记录条数
       COUNT("r"."rating") AS "non_null_ratings" -- 评分值非空的记录条数
FROM "books" AS "b"
LEFT JOIN "ratings" AS "r" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id"
ORDER BY "b"."id";
```

用 3 本假设的书对照三列结果：

| 一本书的评分记录情况 | `joined_rows` | `rating_records` | `non_null_ratings` |
|---|---:|---:|---:|
| 没有评分记录 | **1** | 0 | 0 |
| 1 条记录，但 `rating` 为 `NULL` | 1 | **1** | 0 |
| 2 条记录，`rating` 为 `5`、`NULL` | 2 | 2 | **1** |

第一行的 `1` 来自 `LEFT JOIN` 保留的补空行，不是真实评分记录。因此统计“有多少条评分记录”不能用 `COUNT(*)`；区分“没记录”和“有记录但分值为空”，则要看 `r.book_id` 与 `r.rating` 的差别。

### SQLite 的宽松分组

课堂源码 `groups.sql` 连接 `books` 后输出了 `"title"`，但只写了 `GROUP BY "book_id"`：

```sql
-- SQLite 允许这样写，但 PostgreSQL / 严格模式 MySQL 会报错
SELECT "title", ROUND(AVG("rating"), 2) AS "average_rating"
FROM "ratings"
JOIN "books" ON "books"."id" = "ratings"."book_id"
GROUP BY "book_id";
```

SQLite 允许 `SELECT` 里出现未在 `GROUP BY` 中的非聚合列（从中任取一行的值）。更严谨、可移植的做法是把 `"title"` 也写进 `GROUP BY "books"."id", "books"."title"`，或先按 `book_id` 聚合后再关联书名。

---

## 8. 查询子句书写与阅读顺序

多表查询的**书写顺序**：

```text
SELECT → FROM → JOIN → ON → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT
```

推导结果的**逻辑阅读顺序**（仅帮理解，不等同引擎实际执行顺序）：

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

集合运算写在两个 `SELECT` 之间；要对合并后的最终结果排序，把 `ORDER BY` 写在整条组合查询的**末尾**，不要插在中间分支里。

---

## 方法选择速查

### 读题四问

```text
输出一行是什么？  → 明细、关系对，还是每组汇总
字段来自哪几张表？ → 单表（可用子查询）还是多表（需 JOIN）
关联路径怎么走？  → 直接外键，还是经过关联表跳两次
无匹配记录怎么处理？→ 丢弃（INNER JOIN）还是保留补空（LEFT JOIN）
```

### 主结构选择

```text
A. 只输出外层表字段，条件在另一张表
   ├─ 内层最多 1 个值 → = (子查询)
   └─ 内层是一列名单  → IN (子查询)

B. 要同时输出多张表字段 → JOIN
   ├─ 两边都须匹配 → INNER JOIN
   ├─ 左表全保留   → LEFT JOIN
   ├─ 右表全保留   → RIGHT JOIN（SQLite 3.39.0+）
   └─ 两边全保留   → FULL JOIN（SQLite 3.39.0+）

C. 多对多两侧都要输出 → 经关联表 JOIN 两次

D. 比较两个列对齐的查询结果
   ├─ 共同出现     → INTERSECT
   ├─ 合并去重     → UNION
   ├─ 合并保留重复 → UNION ALL
   └─ 左有右无     → EXCEPT

E. 多行折叠成每组一行 → GROUP BY（筛组加 HAVING）
```

> 这些结构可以自由组合，例如先 `LEFT JOIN` 保全所有书，再 `GROUP BY` 统计每本书的评分。

### 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| `=` 子查询 vs `IN` | 内层最多 1 行 1 列用 `=`；可能产出名单用 `IN` |
| `IN` vs `JOIN` | 只判外层是否在名单里用 `IN`；要展示另一表字段用 `JOIN` |
| `INNER JOIN` vs `LEFT JOIN` | 不需要未匹配行用 `INNER JOIN`；必须保留左表全量用 `LEFT JOIN` |
| `ON` vs `WHERE`（外连接） | 放 `ON` 保留未匹配左行并补空；放 `WHERE` 会筛掉补空行 |
| `JOIN` vs `UNION` | `JOIN` 横向拼列、按条件配对；`UNION` 纵向合并列对齐的结果并去重 |
| `WHERE` vs `HAVING` | `WHERE` 筛分组前的输入行；`HAVING` 筛分组聚合后的组 |
| `COUNT(*)` vs `COUNT(col)` | 左连接后 `COUNT(*)` 会把补空行算成 1；`COUNT(col)` 只数非空值 |
| `DISTINCT` vs 关系粒度 | 连接扩行先核对主外键原因，确需唯一名单时再加 `DISTINCT` |

### 决策样例

**样例 1：找出某作者写过的书**

- 一行是一本书，只输出书名；路径 `authors → authored → books`。
- 写法：主结构用 `IN` 子查询（不扩行）。若题目改为同时输出作者名，再换经 `authored` 的两次 `JOIN`。

**样例 2：列出每本书的平均分，没评分的书也要出现**

- 一行是一本书的汇总，字段跨 `books` 和 `ratings`，无评分必须保留。
- 写法：从 `books` 出发 `LEFT JOIN "ratings"` 再 `GROUP BY "books"."id"`；若同时数评分数，用 `COUNT("ratings"."rating")` 或 `COUNT("ratings"."book_id")`，不用 `COUNT(*)`。

---

## 来源

- [CS50 SQL · Week 1 官方视频](https://cs50.harvard.edu/sql/weeks/1/)
- [CS50 SQL · Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)
- [本地课堂源码](../lecture-source/README.md) · [图片来源说明](images/README.md)
- [SQLite · CLI](https://www.sqlite.org/cli.html) · [SELECT](https://www.sqlite.org/lang_select.html) · [JOIN 子句](https://www.sqlite.org/syntax/join-clause.html) · [表达式与 IN](https://www.sqlite.org/lang_expr.html) · [SQLite 3.39.0 发布说明](https://www.sqlite.org/releaselog/3_39_0.html)

课程材料来自 CS50 / Harvard University，按 [课程许可](https://cs50.harvard.edu/sql/license/) 采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文为中文复习笔记，非官方笔记 1:1 翻译。
