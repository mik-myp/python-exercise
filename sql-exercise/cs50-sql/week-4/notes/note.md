# Week 4 · 视图

视图给一段查询起名字，之后可像表一样查询它。课堂先展示同一段三表连接反复写很繁琐，再把这段查询保存成视图。

先问“这一行代表什么”，再决定保存的是连接明细、每本书的统计，还是某个范围内的记录。视图改变的是查询入口，不自动改变底表数据的所有权或访问权限。

**普通视图保存查询定义，不保存一份固定结果。** 底表变化后，下次查询会反映变化。

## 课堂演示路线

官方课堂先证明“查询可以变简单”，再看视图怎样保存这条查询入口，随后依次讨论汇总、CTE、逻辑分区、隐藏列和软删除。所有会建视图或改表的演示都应使用数据库副本：

| 课堂阶段 | 源码 | 使用数据库 | 关键变化 |
|---|---|---|---|
| 简化三表连接 | [simplifying.sql](../lecture-source/simplifying.sql) | `longlist.db` | 把作者—署名—书籍连接封装成视图 |
| 汇总视图与 CTE | [aggregating.sql](../lecture-source/aggregating.sql) | `longlist.db` | 先按书汇总，再按年汇总；同一个文件继续演示临时视图和 CTE |
| 按年份分区 | [partitioning.sql](../lecture-source/partitioning.sql) | `longlist.db` | 用 `WHERE year = ...` 提供逻辑子集 |
| 隐藏敏感列 | [securing.sql](../lecture-source/securing.sql) | 空库或 `rideshare.db` | 视图输出固定 `Anonymous`，但不是权限控制 |
| 软删除视图写入 | [soft_delete.sql](../lecture-source/soft_delete.sql) | `mfa.db` | 先看到普通视图不能删，再用 `INSTEAD OF` 转成底表标记 |
| 备用软删除版本 | [soft_deletion.sql](../lecture-source/soft_deletion.sql) | `mfa.db` | 与上一行同主题，不能在同一库连续执行 |

`aggregating.sql` 最后的 CTE 有官方语法笔误；笔记中的 CTE 示例已改成可运行写法。`securing.sql` 开头的建表插入只适合空库；对随包 `rideshare.db` 应从查询段开始。`network.db` 是官方包附带但本周脚本未引用的备用数据，不纳入主线。完整执行提醒见[课堂源码说明](../lecture-source/README.md)。

### 源码阅读约定

先在 `longlist.db` 副本上观察普通视图和聚合视图：视图会写入 schema，重复创建同名对象会报错。读 `aggregating.sql` 时按“每本书平均分 → 每年平均分 → 临时视图 → CTE”分段，不要把官方末尾的语法笔误当成 CTE 规则。切到 `rideshare.db` 时只看隐藏列演示；最后换 `mfa.db` 副本观察软删除。普通视图直接删除报错是课堂预期错误，定义 `INSTEAD OF` 后才应重试删除。

## 用视图简化重复查询

源码：[simplifying.sql](../lecture-source/simplifying.sql)，使用 `longlist.db` 副本。

课堂先用 Week 1 的嵌套查询找 Fernanda Melchor 的书，再写出作者、署名、书籍三表连接。若这个连接会被反复使用，就可以把它封装成视图。

使用[课堂 `longlist.db`](../lecture-source/longlist.db)。

先将它复制到临时文件再执行本页建视图示例。`longlist`、`average_book_ratings` 等名称需尚未存在。

书籍按 `id` 区分，作者通过署名关系关联，不用书名或姓名充当唯一身份。

| 表 | 字段 | 含义 |
|---|---|---|
| `authors` | `id` | 作者编号 |
| `authors` | `name` | 作者姓名 |
| `authored` | `author_id` | 署名作者编号 |
| `authored` | `book_id` | 署名书籍编号 |
| `books` | `id` | 书籍编号 |
| `books` | `title` | 书名 |
| `books` | `year` | 入围年份，不是出版年份 |
| `ratings` | `book_id` | 被评分的书籍编号 |
| `ratings` | `rating` | 一条读者评分 |

`authored` 一行是一条作者与书籍的关系；`ratings` 一行是一条评分。要反复查询“作者写了哪些书”，可以把三表的连接封装起来：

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

结果是 `Hurricane Season`、`Paradais`。

这里一行是一条署名，不保证一本书只有一行。如果合作署名存在，书名会重复。

课堂视图只取姓名与书名。若要按实体区分同名对象，应把编号也设计进自己的视图。

<a href="images/author-book-join.jpg"><img src="images/author-book-join.jpg" alt="作者编号和书籍编号通过署名表逐行匹配" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图中粉色列匹配作者，蓝色列匹配书籍。

视图可以只暴露需要的列，关系条件仍然不能省略。图是课堂节选，不是完整结果。


## 用汇总视图明确统计单位

源码：[aggregating.sql](../lecture-source/aggregating.sql)。

简化视图的一行仍是署名明细。当需求变成“每本书的平均分”时，一行从一条评分变为一本书，因此按 `book_id` 分组。连接书籍只是补上书名、年份，不能用连接替代分组。

```sql
CREATE VIEW "average_book_ratings" AS
SELECT "b"."id", "b"."title", "b"."year",
       ROUND(AVG("r"."rating"), 2) AS "rating"
FROM "ratings" AS "r"
JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
GROUP BY "b"."id", "b"."title", "b"."year";

SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "average_book_ratings"
GROUP BY "year"
ORDER BY "year";
```

外层一行是一个入围年份，计算的是**该年每本书平均分的平均值**。

每本书权重相同，不是把该年所有评分混在一起求平均。此处沿用课堂口径，先舍入每本书均分，再计算年度均分。

需要更精确统计时，应明确何时舍入。

输出到视图的非聚合列也被列入 `GROUP BY`。SQLite 对部分未分组列较宽松，但不要依赖这种差异，以免迁移到 PostgreSQL 时失效。

| 示意输入（不是课程实际数据） | 评分条数 | 书籍平均分 |
|---|---:|---:|
| A 书 | 1 | 5 |
| B 书 | 3 | 3 |

两本书等权的均分是 4，把四条评分等权计算则是 3.5。这不是 `AVG` 写法偏好，而是统计对象不同。

当前内连接仅包含有评分的书。若要求无评分的书也出现，需要明确外连接和 `NULL` 口径。


## 临时视图与 CTE 的使用范围

源码：[aggregating.sql](../lecture-source/aggregating.sql)。普通视图会长期留在 schema；课堂接着演示只在当前连接试算的临时视图，再把它改成只属于一条语句的 CTE。它的对象状态可以读成：

```text
books / ratings
  ↓ 每本书一个平均分
average_book_ratings        普通视图，保存于数据库 schema
  ↓ 每年一个平均分
average_ratings_by_year     临时视图，只属于当前连接
```

改用 CTE 时，同名中间结果只在一条 `WITH ... SELECT` 语句内存在，不写入数据库 schema。

要在当前连接中反复试算，可创建 **临时视图**：

```sql
CREATE TEMPORARY VIEW "average_ratings_by_year" ("year", "rating") AS
SELECT "year", ROUND(AVG("rating"), 2)
FROM "average_book_ratings"
GROUP BY "year";

SELECT "year", "rating"
FROM "average_ratings_by_year"
ORDER BY "year";
```

它属于当前连接的临时 schema。另开一个 `sqlite3` 连接看不到，关闭创建它的连接后自动消失。

普通视图存于数据库 schema，重连后仍在，直到显式删除；SQLite 的 `.schema` 会把视图定义一并列出。视图查询里可以写 `ORDER BY`，但如果外层查询需要确定顺序，仍应在外层最终 `SELECT` 写 `ORDER BY`，不能把视图当成天然有序表。

只需要本条语句的中间结果时，用 **CTE（公共表表达式）**：`WITH` 给括号中的查询命名，主查询继续使用它。

```sql
WITH "book_averages" AS (
    SELECT "b"."id", "b"."year",
           ROUND(AVG("r"."rating"), 2) AS "rating"
    FROM "ratings" AS "r"
    JOIN "books" AS "b" ON "r"."book_id" = "b"."id"
    GROUP BY "b"."id", "b"."year"
)
SELECT "year", ROUND(AVG("rating"), 2) AS "rating"
FROM "book_averages"
GROUP BY "year"
ORDER BY "year";
```

内层先得到“一本书一个均分”，外层才得到“一年一个均分”。

分号放在整条语句末尾。CTE 不会成为下一条语句可查询的对象，也不等于先保存结果或保证更快。

| 选择 | 适用场景 | 定义的可见范围 |
|---|---|---|
| 普通视图 | 多次复用的查询入口 | 保存到数据库，其他连接也可使用 |
| 临时视图 | 当前连接反复试算 | 只有创建它的连接 |
| CTE | 一条语句内拆开复杂查询 | 当前语句 |

CTE 名在本条语句内也可以遮蔽同名普通视图，不必先删除普通视图。

这里用不同名称减少混淆。依赖其他视图的视图不会因为依赖被删除就自动改写好。

## 按范围划分逻辑子集

源码：[partitioning.sql](../lecture-source/partitioning.sql)。

同一个网站或应用常常只需要某一年、某一类记录。课堂用 2022 年视图演示逻辑分区：数据仍在一本书表中，视图提供范围更窄的查询入口。

要让某个页面只看 2022 年入围书籍，可以保存行筛选：

```sql
CREATE VIEW "2022" AS
SELECT "id", "title"
FROM "books"
WHERE "year" = 2022;

SELECT "id", "title"
FROM "2022"
ORDER BY "title", "id";
```

数字开头的视图名需用标识符引号。

这里是**逻辑划分**，原书籍仍在同一张表，没有复制或移动。写入底表且符合条件的新记录也会出现。

要移除这个查询入口：

```sql
DROP VIEW "2022";
```

它不删除书籍记录。需要稳定输出顺序时，在实际取结果的最外层写 `ORDER BY`，不要把对象当成天然有序的表。


## 隐藏列与访问权限是两回事

源码：[securing.sql](../lecture-source/securing.sql)。

课堂把用途从“简化查询”扩展到“少暴露一些列”。切换到[课堂 `rideshare.db`](../lecture-source/rideshare.db) 的新副本。`rides` 一行是一趟行程：

| 字段 | 含义 |
|---|---|
| `id` | 行程编号 |
| `origin` | 起点 |
| `destination` | 终点 |
| `rider` | 乘客姓名 |

<a href="images/rides-with-identities.jpg"><img src="images/rides-with-identities.jpg" alt="行程明细包含路线和乘客姓名，分析路线不必暴露姓名" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图中路线是分析需要的信息，乘客姓名则不是。用固定文本替代敏感列：

```sql
CREATE VIEW "analysis" AS
SELECT "id", "origin", "destination", 'Anonymous' AS "rider"
FROM "rides";

SELECT "id", "origin", "destination", "rider"
FROM "analysis"
ORDER BY "id";
```

四条行程均显示 `Anonymous`，底表姓名仍然存在。

**SQLite 视图不是权限屏障。** 能直接读取数据库文件的人仍能查询 `rides`。

这只是应用查询接口的列裁剪，不能据此承诺已经完成匿名化或访问控制。


## 软删除与视图写入

源码：[soft_delete.sql](../lecture-source/soft_delete.sql)。

课堂回到 Week 3 的软删除：原表保留 `deleted` 标记，视图只显示有效藏品。接着先尝试直接删除视图行，看到 SQLite 普通视图不可直接写入，再用 `INSTEAD OF` 触发器把操作转换到底表。切换到[课堂 `mfa.db`](../lecture-source/mfa.db) 的新副本。`collections` 一行是一件藏品：

| 字段 | 含义 |
|---|---|
| `id` | 藏品编号 |
| `title` | 藏品标题 |
| `accession_number` | 唯一、非空的入藏号 |
| `acquired` | 入藏日期，可空 |
| `deleted` | 下方添加的标记，0 为有效，1 为软删除 |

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

原表仍有 4 行，视图剩 3 行。

默认值只在省略该列时使用，不自动禁止显式 `NULL`。实际业务若要求只有 0、1，应在设计时明确非空和取值约束。

<a href="images/soft-delete-marker.jpg"><img src="images/soft-delete-marker.jpg" alt="第一件藏品保留原行，但 deleted 标记变成 1" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图展示“标记而非移除”的变化，部分标题被缩写，第四件标题与分发库不同；运行时以实际数据库为准，不把图片当作完整数据清单。

SQLite 中直接对普通视图执行 `INSERT`、`UPDATE`、`DELETE` 会报错。若希望把“删除视图中的记录”转换为“修改底表标记”，定义 **`INSTEAD OF` 替代触发器**：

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

`OLD` 是这次视图删除选中的旧行，编号把修改定位到原表同一件藏品。

结果原表仍有 4 行，视图剩 2 行。不是视图存了一份数据再被删掉。

## 插入时区分恢复与新增

继续使用 [soft_delete.sql](../lecture-source/soft_delete.sql)。同一个入藏号可能已经软删除，也可能从未存在。按这个唯一、非空标识拆成两个触发条件：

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

`NEW` 是请求插入视图的新行。

已存在时只恢复标记，**不会把传入标题和日期覆盖到旧记录**。新入藏号才插入，并由底表给 `deleted` 默认值 0。

`NOT IN` 在这里依靠入藏号非空，不能忽略它对 `NULL` 的一般行为。

另一个官方文件 [soft_deletion.sql](../lecture-source/soft_deletion.sql) 是替代版本，不在同库重复执行。

课堂源码中保留的预期报错及 CTE 笔误见[使用说明](../lecture-source/README.md)。

## 复习自测

1. 视图保存的是查询定义还是固定结果？底表更新后视图会怎样？
2. `longlist` 视图中一行代表什么？为什么合作署名可能让同一书名出现多行？
3. `average_book_ratings` 中一行代表什么？为什么要先按图书分组？
4. 先求每本书平均分再按年求平均，与把所有评分直接按年混合平均有什么统计差异？
5. 普通视图、临时视图、CTE 的可见范围分别是什么？
6. `DROP VIEW` 删除的是底表数据还是查询入口？
7. 为什么 `WHERE year = 2022` 的视图是逻辑分区，不是复制一份 2022 年表？
8. SQLite 视图隐藏列为什么不能当作访问控制？
9. 直接对普通视图执行 `DELETE` 为什么会报错？
10. `INSTEAD OF DELETE` 触发器把视图删除转换成底表的什么操作？
11. 插入软删除视图时，如何区分“恢复已存在记录”和“新增记录”？
12. 已存在入藏号的插入触发器为什么不覆盖旧标题和日期？
13. 视图定义中的 `ORDER BY` 为什么不能替代外层查询的排序？

## 官方资料与许可

- [CS50 SQL Week 4 视频页](https://cs50.harvard.edu/sql/weeks/4/)
- [完整官方笔记](https://cs50.harvard.edu/sql/notes/4/)
- [SQLite CREATE VIEW](https://www.sqlite.org/lang_createview.html)
- [SQLite WITH 与普通 CTE](https://www.sqlite.org/lang_with.html)
- [SQLite INSTEAD OF 触发器](https://www.sqlite.org/lang_createtrigger.html#instead_of_triggers)
- [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/) 与 [GFM](https://github.github.com/gfm/)
- [本地图片来源与筛选说明](images/README.md)

课程和原图归 CS50 / Harvard University。本文为中文整理；按[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)署名、非商业使用与相同方式共享。本文保留视图演进和课堂源码路径，压缩课程背景输出和低复习价值问答，不作为官方笔记的 1:1 翻译；笔记准备也不代表学习者已经复习或掌握。
