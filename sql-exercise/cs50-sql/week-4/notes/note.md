# Week 4 · 视图与查询复用

## 本周问题与成果

视图给一段查询起名字，之后可像表一样查询它。课堂先展示同一段三表连接反复写很繁琐，再把这段查询保存成视图。

本周复习目标：

1. 说明普通视图保存的是查询定义，不是一份固定结果。
2. 用视图简化重复连接、明确统计单位、提供逻辑子集。
3. 区分普通视图、临时视图和 CTE 的生命周期。
4. 理解视图隐藏列不等于权限控制，以及软删除视图为何需要 `INSTEAD OF` 触发器。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 课堂阶段 | 源码 | 使用数据库 | 观察 |
|---|---|---|---|
| 简化三表连接 | [simplifying.sql](../lecture-source/simplifying.sql) | `longlist.db` 副本 | 把作者—署名—书籍连接封装成视图 |
| 汇总视图与 CTE | [aggregating.sql](../lecture-source/aggregating.sql) | `longlist.db` 副本 | 按书统计，再按年统计 |
| 逻辑分区 | [partitioning.sql](../lecture-source/partitioning.sql) | `longlist.db` 副本 | `WHERE year = ...` 的子集 |
| 隐藏敏感列 | [securing.sql](../lecture-source/securing.sql) | `rideshare.db` / 空库 | 输出 `Anonymous`，不是权限控制 |
| 软删除视图 | [soft_delete.sql](../lecture-source/soft_delete.sql) | `mfa.db` 副本 | `INSTEAD OF DELETE` 改标记 |
| 备用软删除版本 | [soft_deletion.sql](../lecture-source/soft_deletion.sql) | `mfa.db` 副本 | 同主题，不能同库连续执行 |

`aggregating.sql` 末尾的 CTE 有官方语法笔误；本笔记使用可运行写法。`securing.sql` 开头的建表插入只适合空库；对随包 `rideshare.db` 应从查询段开始。

## 课堂检查点

| 检查点 | 必须观察到什么 |
|---|---|
| 查询变入口 | 复杂 `SELECT` 可保存为视图并重复查询 |
| 统计单位变化 | 一行从署名、评分、书、年平均逐层变化 |
| 生命周期变化 | 普通视图、临时视图、CTE 的存在范围不同 |
| 逻辑分区 | 视图仍查询底表，不复制一份 2022 年数据 |
| 隐藏列 | 不输出某列不等于用户无权读底表 |
| 视图写入 | 普通视图不能直接删除，`INSTEAD OF` 转换操作 |
| 恢复与新增 | 唯一标识已存在与不存在时走不同触发器 |

## 核心概念

### 用视图简化重复查询

课堂先用嵌套查询找 Fernanda Melchor 的书，再写出三表连接：

```sql
SELECT "name", "title"
FROM "authors"
JOIN "authored" ON "authors"."id" = "authored"."author_id"
JOIN "books" ON "books"."id" = "authored"."book_id";
```

若这个连接会被反复使用，可封装：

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

这个视图的一行是一条署名。若一本书有多位作者，同一书名会出现多行；这不是视图错误，而是未按 `book_id` 去重或聚合。需要区分同名对象时，应把编号设计进视图。

**普通视图保存查询定义，不保存固定结果。** 底表变化后，下次查询视图会反映变化。`DROP VIEW` 删除查询入口，不删除底表数据。

### 汇总视图与统计单位

先按书汇总评分：

```sql
CREATE VIEW "average_book_ratings" AS
SELECT "b"."id", "b"."title", "b"."year",
       ROUND(AVG("r"."rating"), 2) AS "rating"
FROM "ratings" AS "r"
JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id";
```

一行是一本书的平均分。再按年汇总时，应从每本书的平均分继续计算：

```sql
SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "average_book_ratings"
GROUP BY "year";
```

把所有评分直接按年混合平均，会让评分条数多的书占据更大权重。两种结果都有业务意义，但问题不同：前者是“书的平均分再平均”，后者是“所有读者评分的平均”。

### 临时视图与 CTE

普通视图写入数据库 schema，重连后仍在，直到显式删除：

```sql
CREATE VIEW "average_book_ratings" AS
SELECT ...;
```

临时视图属于当前连接：

```sql
CREATE TEMPORARY VIEW "average_ratings_by_year" ("year", "rating") AS
SELECT "year", ROUND(AVG("rating"), 2)
FROM "average_book_ratings"
GROUP BY "year";
```

另开连接看不到，关闭创建它的连接后自动消失。

CTE 只在一条 `WITH ... SELECT` 语句内存在：

```sql
WITH "book_averages" AS (
    SELECT "b"."id", "b"."year",
           ROUND(AVG("r"."rating"), 2) AS "rating"
    FROM "ratings" AS "r"
    JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
    GROUP BY "b"."id"
)
SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "book_averages"
GROUP BY "year";
```

| 对象 | 可见范围 | 典型用途 |
|---|---|---|
| 普通视图 | 数据库 schema，跨连接 | 长期复用入口 |
| 临时视图 | 当前连接 | 反复试算 |
| CTE | 当前语句 | 分步表达一次查询 |

视图中的 `ORDER BY` 不保证外层查询顺序；外层需要确定顺序时，应在最终 `SELECT` 再写。

### 逻辑分区

```sql
CREATE VIEW "2022" AS
SELECT "id", "title"
FROM "books"
WHERE "year" = 2022;
```

这是逻辑子集，不是复制一份 2022 年表。底表新增、修改或删除 2022 年记录后，视图结果随之变化。分区可简化常用入口，但不是备份、权限隔离或性能优化的自动保证。

### 隐藏列与权限边界

```sql
CREATE VIEW "analysis" AS
SELECT "id", "origin", "destination", 'Anonymous' AS "rider"
FROM "rides";
```

<a href="images/rides-with-identities.jpg"><img src="images/rides-with-identities.jpg" alt="行程明细包含编号、起点、终点和乘客姓名，分析路线不必暴露姓名" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：路线和编号是分析入口，乘客姓名是敏感身份信息；上图提示视图选择列的范围，不代表已经禁止读取底表。

视图可以不输出 `rides` 中的敏感列，也可以把固定值呈现为一个新列。但在 SQLite 中，这只是查询结果没有暴露该列，**不构成访问控制**。有权限读取底表的人仍可绕过视图。

真正的权限控制要在支持账号和授权的 DBMS 中配置；Week 6 的 MySQL `GRANT` 会重新讨论。

### 软删除视图与 `INSTEAD OF`

先给底表加软删除标记：

```sql
ALTER TABLE "collections"
ADD COLUMN "deleted" INTEGER DEFAULT 0;

UPDATE "collections"
SET "deleted" = 1
WHERE "title" = 'Farmers working at dawn';

CREATE VIEW "current_collections" AS
SELECT "id", "title", "accession_number", "acquired"
FROM "collections"
WHERE "deleted" = 0;
```

原表仍有 4 行，视图只显示未删除行。SQLite 中直接对普通视图执行 `DELETE` 会报错；要删除视图中的记录，需要把操作转换成底表 `UPDATE`：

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

<a href="images/soft-delete-marker.jpg"><img src="images/soft-delete-marker.jpg" alt="第一件藏品保留原行，但 deleted 标记变成 1" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

不是视图保存了一份数据再被删除；触发器把视图上的删除请求转换成底表标记更新。

### 插入时区分恢复与新增

同一个入藏号可能已软删除，也可能从未存在：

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

已存在时只恢复标记，不覆盖旧标题和日期；新入藏号才插入。`NOT IN` 依赖入藏号非空，不能忽略它对 `NULL` 的一般行为。

## 预期错误与运行提醒

- 建视图或修改表前复制数据库；`longlist`、`average_book_ratings` 等同名对象可能已存在。
- 普通视图会写入 schema，重复创建同名视图会报错。
- `DROP VIEW` 只删除视图入口，不删除底表数据。
- 视图隐藏列不是权限控制。
- 普通视图直接 `INSERT` / `UPDATE` / `DELETE` 通常报错；是否可写取决于 DBMS 和视图定义。
- `INSTEAD OF` 触发器拦截视图操作，不是底表触发器的替代品。
- `soft_delete.sql` 与 `soft_deletion.sql` 是同主题版本，不能在同一库连续执行。

## 跨周连接

- Week 1 的连接与分组是视图定义的基础。
- Week 3 的软删除在这里变成可查询、可写入的业务入口。
- Week 5 会从“查询复用”继续走向执行计划和索引优化。
- Week 6 将在 MySQL 中用视图和 `GRANT` 讨论真正的访问授权。

## 复习自测

### 闭卷问题

1. 视图保存的是查询定义还是固定结果？
2. 底表更新后，普通视图查询结果会怎样？
3. `longlist` 视图中一行代表什么？为什么合作署名可能让同一书名重复？
4. `average_book_ratings` 中一行代表什么？
5. 先求每本书平均分再按年平均，与把所有评分直接按年平均有什么差别？
6. 普通视图、临时视图、CTE 的可见范围分别是什么？
7. `DROP VIEW` 删除什么？
8. 为什么 `WHERE year = 2022` 是逻辑分区，不是复制一份表？
9. SQLite 视图隐藏列为什么不是访问控制？
10. 普通视图直接 `DELETE` 为什么报错？
11. `INSTEAD OF DELETE` 把视图删除转换成底表什么操作？
12. 插入软删除视图时，如何区分恢复与新增？
13. 已存在入藏号的插入触发器为什么不覆盖旧标题和日期？

### 运行观察题

1. 创建作者—书籍视图后，分别查询全部行和某位作者，确认底表变化会反映到视图。
2. 对比“每本书平均分再按年平均”和“所有评分直接按年平均”的结果，解释差异。
3. 在 `mfa.db` 副本上执行 `INSTEAD OF DELETE`，分别查询底表和视图行数，说明原行为什么仍存在。

## 官方资料与许可

课程和原图归 CS50 / Harvard University。本文为中文整理；按[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)署名、非商业使用与相同方式共享。本文保留视图演进和课堂源码路径，压缩课程背景输出和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。

参考文档：

- [CS50 SQL Week 4 视频页](https://cs50.harvard.edu/sql/weeks/4/)
- [CS50 SQL Week 4 官方笔记](https://cs50.harvard.edu/sql/notes/4/)
- [SQLite CREATE VIEW](https://www.sqlite.org/lang_createview.html)
- [SQLite WITH 与普通 CTE](https://www.sqlite.org/lang_with.html)
- [SQLite INSTEAD OF 触发器](https://www.sqlite.org/lang_createtrigger.html)
