# Week 4 · Viewing（视图与查询复用）复习讲义

最近更新：2026-11-20

重复使用的查询适合封装成什么？视图保存的是查询定义还是查询结果？本周用视图和 CTE 逐步回答这些问题，再看汇总、生命周期与受限写入。需要先理解 [Week 1 的连接与分组](../../week-1/notes/note.md)，后半篇还使用 [Week 3 的软删除与触发器](../../week-3/notes/note.md#6-触发器)；回查选择见[方法选择速查](#方法选择速查)。

各节使用 SQLite 课堂库的工作副本：图书视图用 `longlist.db`，隐藏乘客身份用 `rideshare.db`，软删除用 `mfa.db`。按[课堂源码说明](../lecture-source/README.md)选择和复制数据库。

## 课堂主线

### 1. 用视图简化重复查询

每次按作者找书都重写三表连接，容易把匹配关系和本次筛选混在一起。课堂先写出可复用的连接：

```sql
SELECT "name", "title"
FROM "authors"
JOIN "authored" ON "authors"."id" = "authored"."author_id"
JOIN "books" ON "books"."id" = "authored"."book_id";
```

再把不随某个作者变化的连接部分保存为视图；本次要找谁，则留在外层 SELECT：

```sql
CREATE VIEW "longlist" AS
SELECT "name", "title"
FROM "authors"
JOIN "authored" ON "authors"."id" = "authored"."author_id"
JOIN "books" ON "books"."id" = "authored"."book_id";

SELECT "title"
FROM "longlist"
WHERE "name" = 'Fernanda Melchor'
ORDER BY "title";
```

<a href="images/author-book-join.jpg"><img src="images/author-book-join.jpg" alt="作者编号和书籍编号通过署名表逐行匹配" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

这里分了两层责任：`CREATE VIEW` 命名“作者与书的署名关系”，后面的 SELECT 仍可筛选作者、选书名和排序。封装没有改变一行的粒度：一本书有多位作者时，同一书名仍可能出现多行；要区分同名对象，视图还应包含编号。

**普通视图保存查询定义，不保存固定结果。** 查询视图时，数据库仍按定义读取底表，所以底表变化后下次查询会反映变化。`DROP VIEW` 删除查询入口，不删除底表数据。

### 2. 汇总视图与统计单位

先按书汇总评分，本例只包含有评分记录的书；这是因为查询从 `ratings` 出发并使用普通 `JOIN`。如果要保留无评分的书，应从 `books` 出发用 `LEFT JOIN`（参见 [Week 1 分组](../../week-1/notes/note.md#7-group-by-与-having)）。只在需要展示的最外层舍入，避免先把每本书的均值舍入再参与年均计算：

```sql
CREATE VIEW "average_book_ratings" AS
SELECT "b"."id", "b"."title", "b"."year",
       AVG("r"."rating") AS "rating"
FROM "ratings" AS "r"
JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id", "b"."title", "b"."year";
```

视图的一行是一本书的平均分；再按年汇总时，应明确统计单位：

```sql
SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "average_book_ratings"
GROUP BY "year";
```

这是“每本书平均分再按年平均”。下面的假设数据只用于对照两种统计单位：

| 同一年中的书 | 评分条数 | 书内平均分 |
|---|---|---|
| A | 1 | 5 |
| B | 3 | 1 |

每本书算一份，年均是 `(5 + 1) / 2 = 3`；每条评分算一份，年均是 `(5 + 1 + 1 + 1) / 4 = 2`。分母不同，所以两种口径回答不同问题，不能只因都写 `AVG()` 就认为相同。

### 3. 普通视图、临时视图与 CTE

基本语法形态：

```text
CREATE [TEMPORARY] VIEW 视图名 AS
SELECT ...;

WITH CTE 名 AS (
    SELECT ...
)
SELECT ...;
```


普通视图写入数据库 schema，跨连接存在，直到显式删除。临时视图只登记在当前连接，因此另一连接不能直接使用它：

```sql
CREATE TEMPORARY VIEW "average_ratings_by_year" ("year", "rating") AS
SELECT "year", ROUND(AVG("rating"), 2)
FROM "average_book_ratings"
GROUP BY "year";
```

CTE 只在一条 `WITH ... SELECT` 语句内存在；它把中间结果命名，供同一条主查询继续使用：

```sql
WITH "book_averages" AS (
    SELECT "b"."id", "b"."year",
           AVG("r"."rating") AS "rating"
    FROM "ratings" AS "r"
    JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
    GROUP BY "b"."id", "b"."year"
)
SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "book_averages"
GROUP BY "year";
```

三种写法都能给查询步骤命名，区别首先在名字的可见范围，而不是计算口径：

| 需要如何复用 | 选择 | 生命周期 |
|---|---|---|
| 其他连接、脚本也要反复使用 | 普通视图 | 定义存入 schema，直到删除 |
| 当前客户端中多次试算 | 临时视图 | 只在当前连接可见 |
| 仅为当前查询表达“先书均、再年均” | CTE | 名字只供这一条语句使用 |

上面的 CTE 先让每本书产生一个未舍入均值，再由主查询按年份平均；它和前面的两层视图表达相同统计思路，只是没有留下长期查询入口。命名不自动复制底表，也不改变一行是书还是年份。

视图内部排序不承诺外层最终顺序，展示时仍在最外层写 `ORDER BY`。临时视图若依赖另一个视图，后者被删除会令查询失效；这表示依赖定义缺失，不是原始数据被删掉。

### 4. 逻辑分区

```sql
CREATE VIEW "2022" AS
SELECT "id", "title"
FROM "books"
WHERE "year" = 2022;
```

这是逻辑子集，不是复制一份 2022 年表。底表新增、修改或删除 2022 年记录后，查询条件重新作用于底表，视图结果随之变化。分区可简化常用入口，但不是备份、权限隔离或性能优化的自动保证。

### 5. 隐藏列与权限边界

```sql
CREATE VIEW "analysis" AS
SELECT "id", "origin", "destination", 'Anonymous' AS "rider"
FROM "rides";
```

<a href="images/rides-with-identities.jpg"><img src="images/rides-with-identities.jpg" alt="行程明细包含编号、起点、终点和乘客姓名，分析路线不必暴露姓名" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

视图可以不输出敏感列，也可以把固定值呈现为新列。但在 SQLite 中，这只是查询结果没有暴露该列，**不构成访问控制**：能读取数据库文件或底表的人仍可绕过视图。真正的权限控制要在支持账号和授权的 DBMS 中配置。

### 6. 软删除视图与 `INSTEAD OF`

基本语法形态：

```text
CREATE TRIGGER 触发器名
INSTEAD OF [INSERT | UPDATE | DELETE]
ON 视图名
FOR EACH ROW
BEGIN
    转换到底表的语句;
END;
```


先给底表加软删除标记：

```sql
ALTER TABLE "collections"
ADD COLUMN "deleted" INTEGER DEFAULT 0;

CREATE VIEW "current_collections" AS
SELECT "id", "title", "accession_number", "acquired"
FROM "collections"
WHERE "deleted" = 0;
```

SQLite 普通视图本身只读。这里用 `INSTEAD OF DELETE` 接住视图上的删除操作，并把它转换成底表 `UPDATE`：

```sql
CREATE TRIGGER "delete"
INSTEAD OF DELETE ON "current_collections"
FOR EACH ROW
BEGIN
    UPDATE "collections"
    SET "deleted" = 1
    WHERE "id" = OLD."id";
END;

DELETE FROM "current_collections"
WHERE "title" = 'Imaginative landscape';
```

<a href="images/soft-delete-marker.jpg"><img src="images/soft-delete-marker.jpg" alt="藏品保留原行，但 deleted 标记变成 1" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

沿这条 DELETE 追踪的是同一条底表记录，不是两份数据：

| 步骤 | 发生的变化 |
|---|---|
| 筛选视图 | 找出目前 `deleted=0` 且标题匹配的行 |
| 触发替代动作 | `OLD.id` 带着目标行身份进入触发器 |
| 更新底表 | 同一 `id` 的 `deleted` 改为 1，物理行保留 |
| 再查询视图 | 该行不再满足 `deleted=0`，所以不可见 |

因此视图上的删除请求被转换成底表标记更新；“从视图消失”不等于底表物理删除。恢复与新增要由下面的插入触发器分别定义。

### 7. 插入时区分恢复与新增

先按入藏号查底表，而不是只查隐藏了软删除行的视图：同一个入藏号可能仍在底表中，也可能从未存在。下面两个触发器分别定义恢复和新增动作：

```sql
CREATE TRIGGER "insert_when_exists"
INSTEAD OF INSERT ON "current_collections"
FOR EACH ROW
WHEN NEW."accession_number" IN (
    SELECT "accession_number" FROM "collections"
)
BEGIN
    UPDATE "collections"
    SET "deleted" = 0
    WHERE "accession_number" = NEW."accession_number";
END;

CREATE TRIGGER "insert_when_new"
INSTEAD OF INSERT ON "current_collections"
FOR EACH ROW
WHEN NEW."accession_number" NOT IN (
    SELECT "accession_number" FROM "collections"
)
BEGIN
    INSERT INTO "collections" ("title", "accession_number", "acquired")
    VALUES (NEW."title", NEW."accession_number", NEW."acquired");
END;
```

`WHEN` 决定是否执行触发体，`NEW` 表示本次提交给视图的值。以非空且合法的入藏号为前提，沿代码看底表的最终变化：

| 写入前的底表状态 | 这次写入的效果 | 标题和日期取自哪里 |
|---|---|---|
| 入藏号存在，`deleted=1` | 同一旧行恢复为 `deleted=0` | 保留旧值，不采用本次提交的新值 |
| 入藏号存在，`deleted=0` | 该行仍为可见状态，不新增同号行 | 保留旧值 |
| 入藏号不存在 | 插入一行，`deleted` 使用默认 `0` | 采用 `NEW.title`、`NEW.acquired` |

所以这里的“向视图插入”不是统一的“新建一件藏品”：登记号已存在时，即使提交了不同标题，代码也只处理删除标记。若业务需要改标题，应另外定义更新动作，不能从这次 INSERT 推断旧标题已被覆盖。

`NOT IN` 的候选来自非空的 `accession_number` 列，调用方也必须提供非空入藏号。若传入 NULL，这两类条件不能保证完成有效写入；不能用“没有报错”代替底表检查，也不把本例扩展成通用输入校验方案。

课堂源码中的同名视图、重复脚本和官方笔误不应在同一个数据库中连续执行；运行方式见[课堂源码说明](../lecture-source/README.md)。

### 8. 查询复用语法与书写顺序

| 对象 | 书写顺序 |
|---|---|
| 普通视图 | `CREATE VIEW` → 视图名 → `AS` → 查询 |
| 临时视图 | `CREATE TEMPORARY VIEW` → 视图名 → `AS` → 查询 |
| CTE | `WITH` → CTE 名 → `AS (...)` → 主 `SELECT` |
| 逻辑分区视图 | 视图名 → `AS SELECT` → 来源表 → `WHERE` 子集条件 |
| `INSTEAD OF` 触发器 | 触发器名 → `INSTEAD OF` 操作 → `ON` 视图 → 触发体 |

CTE 要写在整条主查询之前；视图查询中的 `ORDER BY` 不保证外层查询顺序，最终顺序应在外层 `SELECT` 里定义。

## 方法选择速查


### 1. 先读题四问

```text
查询会被复用多久？
视图一行代表什么？
视图是为了入口、统计、子集，还是展示？
需要通过视图写入底表吗？
```

### 2. 选择主结构

```text
A. 长期复用查询入口 → CREATE VIEW
B. 只在当前连接试算 → CREATE TEMPORARY VIEW
C. 只在一条查询内分步 → WITH ... AS
D. 常用逻辑子集 → 视图 + WHERE
E. 不输出敏感列 → 投影视图，但不是权限控制
F. 视图上删除软删除行 → INSTEAD OF DELETE 触发器
G. 视图上插入可能存在的软删除行 → 区分恢复与新增触发器
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| 视图 vs数据副本 | 视图保存定义；查询时读取底表当前数据 |
| 普通视图 vs临时视图 | 前者跨连接；后者只属于当前连接 |
| 临时视图 vsCTE | 前者可在当前连接多条查询复用；后者只属于一条语句 |
| `DROP VIEW` vs删数据 | 前者删除入口定义，不动底表 |
| 平均的平均 vs全部评分平均 | 先确认统计单位是一本书还是一条评分 |
| 逻辑分区 vs备份 | 前者仍是查询；后者需要独立数据副本 |
| 隐藏列 vs权限 | 不输出不等于无权读取底表 |
| 视图删除 vs底表删除 | 普通视图通常不可直接删除；`INSTEAD OF` 可转换操作 |
| 恢复软删除行 vs新增行 | 入藏号已存在则恢复；不存在才插入 |

### 4. 两个完整决策样例

#### 样例 1：长期提供“作者—图书”查询入口

- 读题：连接会被多次使用；一行是一条署名；需要跨连接存在。
- 推理：保存查询定义；查询时再从底表取得当前连接结果，而不是复制一份结果。
- 结论：用普通 `CREATE VIEW`；查询时再按作者或书名筛选。

#### 样例 2：计算每一年的平均图书评分

- 读题：最终一行是一年；先有一本书一个平均分，再按年汇总。
- 推理：不能把所有评分直接混在一起平均，因为那会按评分条数加权，除非题目明确要“读者评分的平均”。
- 结论：先按 `book_id` 聚合，再按 `year` 聚合；可用视图或 CTE 分步表达。

## 来源

- [CS50 SQL · Week 4 官方视频](https://cs50.harvard.edu/sql/weeks/4/)
- [CS50 SQL · Week 4 官方笔记](https://cs50.harvard.edu/sql/notes/4/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · CREATE VIEW](https://www.sqlite.org/lang_createview.html)
- [SQLite · WITH 与 CTE](https://www.sqlite.org/lang_with.html)
- [SQLite · CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
