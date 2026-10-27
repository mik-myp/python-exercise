# Week 3 · 写入与维护数据

## 本周问题与成果

前两周先读已有表、再设计结构；本周开始真正写入数据。查询决定“读到哪些行”，写入决定“哪些行发生什么变化”。

本周复习目标：

1. 按新增事实、修改字段、移除行、暂时隐藏四类需求选择 `INSERT`、`UPDATE`、`DELETE` 或软删除。
2. 在写入前确认一行的含义、定位条件和外键约束。
3. 理解约束失败、CSV 空字段、触发器和软删除带来的状态变化。
4. 不把有状态课堂源码当成可整包串跑的初始化脚本。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 课堂阶段 | 源码起点 | 前提与关键变化 |
|---|---|---|
| 建表与单行插入 | [schemas/insert/schema.sql](../lecture-source/schemas/insert/schema.sql) → [insert0.sql](../lecture-source/insert/insert0.sql) | 新库；末尾约束报错是预期演示 |
| 批量插入 | [insert1.sql](../lecture-source/insert/insert1.sql) | 新库；观察一条语句内多行结果 |
| 导入完整 CSV | [insert/import/import0/import0.sql](../lecture-source/insert/import/import0/import0.sql) | 新目标表；跳过表头 |
| 导入缺主键 CSV | [insert/import/import1/import1.sql](../lecture-source/insert/import/import1/import1.sql) | 先进中转表，再选列插入 |
| 单表删除 | [schemas/delete/schema0.sql](../lecture-source/schemas/delete/schema0.sql) → [delete0.sql](../lecture-source/delete/delete0.sql) | 七行起点；先确认 `WHERE` |
| 外键拒绝删除 | [schemas/delete/schema1.sql](../lecture-source/schemas/delete/schema1.sql) → [delete1.sql](../lecture-source/delete/delete1.sql) | 启用外键；父行被引用时报错 |
| 级联删除关联 | [schemas/delete/schema2.sql](../lecture-source/schemas/delete/schema2.sql) → [delete2.sql](../lecture-source/delete/delete2.sql) | 删除父行时连带删除关联行 |
| 更新归属 | [schemas/update/schema.sql](../lecture-source/schemas/update/schema.sql) → [update0.sql](../lecture-source/update/update0.sql) | 第一条漏 `WHERE` 是教学错误 |
| 清洗投票文本 | [update1.sql](../lecture-source/update/update1.sql) | 在 `update/` 目录导入并清洗 |
| 触发器 | [schemas/triggers/schema.sql](../lecture-source/schemas/triggers/schema.sql) → [triggers.sql](../lecture-source/triggers/triggers.sql) | 新库；启用外键，自动记买卖 |
| 软删除 | [delete/soft/delete.sql](../lecture-source/delete/soft/delete.sql) | 加标记列，用 `UPDATE` 隐藏 |

目录中还有官方重复路径、旧 schema 和 `soft_delete.sql` 同主题版本；以上表和源码 README 的可运行路径为准。

## 课堂检查点

| 检查点 | 必须观察到什么 |
|---|---|
| 新增一件藏品 | 列清单与 `VALUES` 按位置对应；省略主键可自动生成编号 |
| 约束报错 | `NOT NULL`、`UNIQUE` 阻止不合规数据 |
| 一条语句写多行 | 某行失败会影响本条 `INSERT` |
| CSV 导入 | 表头、空字段、目标列不是一回事 |
| 删除前确认 | 相同条件的 `SELECT` 先显示会命中哪些行 |
| 外键动作 | 被引用父行不能随意删除；动作决定子行如何处理 |
| 更新 | `SET` 决定变成什么，`WHERE` 决定哪些行 |
| 触发器 | `OLD` / `NEW` 指向变化前后的行 |
| 软删除 | 原行保留，查询必须配合筛选 |

## 核心概念

### 插入与自动编号

课堂表的一行是 MFA 的一件藏品：

```sql
CREATE TABLE "collections" (
    "id" INTEGER,
    "title" TEXT NOT NULL,
    "accession_number" TEXT NOT NULL UNIQUE,
    "acquired" NUMERIC,
    PRIMARY KEY ("id")
);
```

`id` 是数据库主键；`accession_number` 是馆内登记号。两者不是同一个概念。

**`INSERT INTO ... VALUES`** 指定接收数据的列，值按列清单位置对应：

```sql
INSERT INTO "collections" ("id", "title", "accession_number", "acquired")
VALUES (1, 'Profusion of flowers', '56.257', '1956-04-12');

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Farmers working at dawn', '11.6152', '1911-08-03');
```

显式列清单可以与表定义顺序不同；省略列清单时才必须按表定义顺序提供所有值。

省略 SQLite 整数主键时，通常自动生成新编号。普通整数主键按当前最大编号生成，删除最高编号后可能复用；`AUTOINCREMENT` 防止复用已提交的历史编号，但不填补空号，也不保证连续。业务编号是否允许复用，应从设计时决定。

<a href="images/collections-inserted.jpg"><img src="images/collections-inserted.jpg" alt="collections 表插入两条藏品记录后的结果，第二条自动生成 id 为 2" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 约束与多行插入

约束是数据进入表前的护栏：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES (NULL, NULL, '1900-01-10');
```

该语句会触发 `NOT NULL` 错误；重复登记号会触发 `UNIQUE` 错误。报错说明语句违反 schema，不是 SQLite 环境故障。

多行插入用一个 `VALUES` 列表写多组括号：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Imaginative landscape', '56.496', NULL),
       ('Peonies and butterfly', '06.1899', '1906-01-01');
```

一条多行 `INSERT` 是一个语句级单元；某行违反约束时，本条语句不会部分成功插入。它与“多个语句组成的事务”不是同一概念。

### CSV 导入与查询转存

已有目标表时，CSV 第一行通常是表头，应跳过：

```text
.import --csv --skip 1 mfa.csv collections
```

若 CSV 没有目标表，或目标表有自动主键而 CSV 缺少对应列，可先进中转表：

```text
.import --csv mfa.csv temp
```

再选列插入目标表：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
SELECT "title", "accession_number", "acquired"
FROM "temp";

DROP TABLE "temp";
```

CSV 空字段导入后通常是空字符串或空值形式，不自动等于 SQL `NULL`。需要缺失语义时，必须检查并显式清洗：

```sql
UPDATE "collections"
SET "acquired" = NULL
WHERE "acquired" = '';
```

### 删除与外键动作

`DELETE FROM 表` 不带 `WHERE` 会删除整表数据。删除前先用相同条件查询：

```sql
SELECT "id", "title"
FROM "collections"
WHERE "title" = 'Spring outing';

DELETE FROM "collections"
WHERE "title" = 'Spring outing';
```

启用外键后，删除被引用的父行会受到约束影响：

```sql
PRAGMA foreign_keys = ON;
```

常见 `ON DELETE` 动作：

| 动作 | 父行仍被引用时 |
|---|---|
| `NO ACTION` | 默认；不清理子行，仍须通过外键检查，通常拒绝删除 |
| `RESTRICT` | 有依赖时立即拒绝 |
| `SET NULL` | 子行保留，引用列置 `NULL` |
| `SET DEFAULT` | 引用列置默认值；默认值也必须满足外键 |
| `CASCADE` | 自动删除引用该父行的子行 |

`NO ACTION` 不表示关闭约束或允许悬空引用。级联删除只沿声明的关系传播，不会自动删除所有业务上相关的其他表。

<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="created 表通过 artist_id 和 collection_id 连接艺术家与藏品" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 更新

**`UPDATE ... SET ... WHERE`** 修改匹配行的指定字段：

```sql
UPDATE "created"
SET "artist_id" = (
    SELECT "id"
    FROM "artists"
    WHERE "name" = 'Li Yin'
)
WHERE "collection_id" = (
    SELECT "id"
    FROM "collections"
    WHERE "title" = 'Farmers working at dawn'
);
```

`SET` 的子查询找新作者编号；`WHERE` 的子查询定位目标作品。不要因为只改一列而省略 `WHERE`。课堂源码中的漏 `WHERE` 示例会把全部归属改成同一作者，应在临时库观察。

数据清洗同样是更新。例如先统一去空格和大写，再修正拼写错误；清洗规则应保留业务判断，不能只凭字符串相似度自动改数据。

### 触发器

触发器在 `INSERT`、`UPDATE`、`DELETE` 等事件发生时自动执行一组 SQL：

```sql
CREATE TABLE "transactions" (
    "id" INTEGER,
    "title" TEXT,
    "action" TEXT,
    PRIMARY KEY ("id")
);

CREATE TRIGGER "sell"
BEFORE DELETE ON "collections"
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (OLD."title", 'sold');
END;

CREATE TRIGGER "buy"
AFTER INSERT ON "collections"
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (NEW."title", 'bought');
END;
```

`OLD` 是变化前的行，`NEW` 是变化后的行。`DELETE` 只有 `OLD`，`INSERT` 只有 `NEW`，`UPDATE` 两者都有。SQLite 按受影响行触发，改三行可能产生三条流水。

触发器不能把失败的写入变成成功，也不保证外部世界真的发生买卖。它只响应数据库中的事件。

### 软删除

物理删除会移除整行；软删除保留原行，用标记表示不可见：

```sql
ALTER TABLE "collections"
ADD COLUMN "deleted" INTEGER DEFAULT 0;

UPDATE "collections"
SET "deleted" = 1
WHERE "title" = 'Farmers working at dawn';

SELECT "id", "title"
FROM "collections"
WHERE "deleted" = 0
ORDER BY "id";
```

软删除后：

- 物理行仍在，可把标记改回 `0` 恢复。
- 所有需要隐藏该数据的查询都必须带条件。
- 唯一登记号仍被原行占用。
- 只监听 `DELETE` 的触发器不会触发。
- `DEFAULT 0` 不等于 `NOT NULL`；显式写入 `NULL` 仍可能合法，应按业务需要加约束。

若隐私或合规要求真正删除数据，软删除不能替代物理删除。

## 预期错误与运行提醒

- 写入演示必须使用临时库或数据库副本，不能直接修改课堂原件。
- 每个源码组有自己的初始状态；不要递归执行整个 `lecture-source/`。
- 约束报错、漏 `WHERE`、外键拒绝删除可能是教学目标；不要用 `-bail` 或自动跳过把它们全部当作故障。
- 每个新 SQLite 连接都应显式执行 `PRAGMA foreign_keys = ON;`。
- 多行 `INSERT` 的原子范围与事务不同；事务在 Week 5 展开。
- CSV 空字段与 SQL `NULL` 需要区分。
- 软删除不是安全删除，也不是自动查询过滤。

## 跨周连接

- Week 2 设计结构和约束，本周让数据进入并维护这些结构。
- Week 4 将把常用查询封装成视图，并把软删除表与 `INSTEAD OF` 触发器结合。
- Week 5 用事务把多个写入组成工作单元，并处理并发写入。
- Week 6 的存储过程会继续复用买卖流水和软删除思想。

## 复习自测

### 闭卷问题

1. `INSERT INTO ... (columns) VALUES ...` 中，列清单和值的对应关系由什么决定？
2. 省略整数主键时，SQLite 通常如何生成编号？删除最高编号后可能发生什么？
3. `AUTOINCREMENT` 防止什么？为什么不保证连续编号？
4. 一条多行 `INSERT` 中某行违反约束时，本条语句会发生什么？
5. 已有表中导入 CSV 时为什么要跳过表头？
6. CSV 空字段为什么不是自动的 SQL `NULL`？如何清洗？
7. `DELETE` 前为什么要先用相同条件 `SELECT`？
8. `NO ACTION`、`RESTRICT`、`SET NULL`、`SET DEFAULT`、`CASCADE` 分别做什么？
9. `UPDATE` 中 `WHERE` 和 `SET` 的职责有什么不同？
10. 触发器中 `OLD` / `NEW` 分别指向什么？
11. 软删除为什么不触发只监听 `DELETE` 的触发器？
12. 软删除后唯一登记号为什么仍被占用？
13. 为什么不能把整个 `lecture-source/` 目录一键串跑？

### 运行观察题

1. 在新库执行 `insert0.sql`，分别记录成功插入和两条预期约束报错。
2. 建含外键的 `created` 表，尝试删除被引用艺术家，再对比 `ON DELETE CASCADE` 后的 `created` 行数。
3. 给 `collections` 增加 `deleted` 标记，软删除一条后分别查询 `deleted = 0` 和全部行，对比行数。

## 官方资料与许可

课程内容与原图署名 CS50 / Harvard University，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 及[课程许可页](https://cs50.harvard.edu/sql/license/) 使用。中文说明与示例取舍为本地整理；本文保留写入操作生命周期和课堂源码路径，压缩课程搭建过程和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。

参考文档：

- [CS50 SQL Week 3 视频与源码](https://cs50.harvard.edu/sql/weeks/3/)
- [CS50 SQL Lecture 3 完整官方笔记](https://cs50.harvard.edu/sql/notes/3/)
- [SQLite 外键动作](https://www.sqlite.org/foreignkeys.html#fk_actions)
- [SQLite 自动编号与 AUTOINCREMENT](https://www.sqlite.org/autoinc.html)
- [SQLite 触发器](https://www.sqlite.org/lang_createtrigger.html)
- [SQLite CLI 与 CSV 导入](https://www.sqlite.org/cli.html)
- [SQLite 默认约束冲突处理](https://www.sqlite.org/lang_conflict.html)
