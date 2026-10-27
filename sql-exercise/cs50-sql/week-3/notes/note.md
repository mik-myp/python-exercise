# Week 3 · 写入与维护数据

前两周先读已有表、再设计结构；本周开始真正写入数据。查询决定“读到哪些行”，写入则决定“哪些行发生什么变化”。

先确认一行的含义、定位条件与关联约束，再选择 `INSERT`、`DELETE` 或 `UPDATE`。触发器负责把某种写入自动联动到其他表；软删除则用标记替代物理移除。

## 课堂演示路线

官方课堂按“先放入数据，再删除、更新，最后让规则自动执行”的顺序推进。Week 3 的源码状态性很强，下表每组都应使用全新的临时数据库，不要把所有脚本连续倒入同一个库：

| 课堂阶段 | 源码起点 | 前提与关键变化 |
|---|---|---|
| 建表与单行插入 | [schemas/insert/schema.sql](../lecture-source/schemas/insert/schema.sql) → [insert0.sql](../lecture-source/insert/insert0.sql) | 先建空表；末尾两条约束报错是预期演示 |
| 批量插入 | [insert1.sql](../lecture-source/insert/insert1.sql) | 一条语句写多行，约束失败影响本条语句 |
| 导入完整 CSV | [import0](../lecture-source/insert/import/import0/import0.sql) | CSV 与目标表四列对齐，跳过表头 |
| 导入缺主键 CSV | [import1](../lecture-source/insert/import/import1/import1.sql) | 先进普通中转表，再选列插入目标表 |
| 单表删除 | [schema0.sql](../lecture-source/schemas/delete/schema0.sql) → [delete0.sql](../lecture-source/delete/delete0.sql) | 七行起点；先确认 `WHERE` 命中范围 |
| 外键拒绝删除 | [schema1.sql](../lecture-source/schemas/delete/schema1.sql) → [delete1.sql](../lecture-source/delete/delete1.sql) | 同一连接启用外键；第一条删除预期失败 |
| 级联删除关联 | [schema2.sql](../lecture-source/schemas/delete/schema2.sql) → [delete2.sql](../lecture-source/delete/delete2.sql) | 删除父行时连带删除子表关联行 |
| 更新归属 | [update/schema.sql](../lecture-source/schemas/update/schema.sql) → [update0.sql](../lecture-source/update/update0.sql) | 第一条故意漏 `WHERE`，不能当初始化脚本 |
| 清洗投票文本 | [update1.sql](../lecture-source/update/update1.sql) 与 [votes.csv](../lecture-source/update/votes.csv) | 在 `update/` 目录先 `.mode csv`，再导入和清洗 |
| 触发器 | [triggers/schema.sql](../lecture-source/schemas/triggers/schema.sql) → [triggers.sql](../lecture-source/triggers/triggers.sql) | 建库后启用外键，自动记买卖事件 |
| 软删除 | [delete.sql](../lecture-source/delete/soft/delete.sql) | 加标记列并 `UPDATE`，原行仍保留 |

目录中还保留了官方重复路径和旧 schema 版本，另有 `soft_delete.sql` 同主题版本；其中若干 `IF NOT EXISTS` 写法会导致 SQLite 语法错误。运行时以上表和[课堂源码说明](../lecture-source/README.md)的可运行路径为准。

### 源码阅读约定

写入前先选操作对象：

| 需求 | 首选操作 | 额外检查 |
|---|---|---|
| 新增一条事实 | `INSERT` | 列清单与值是否按位置对应 |
| 修改现有行的字段 | `UPDATE ... WHERE` | 是否先确认命中范围 |
| 物理移除整行 | `DELETE ... WHERE` | 外键、触发器和备份后果 |
| 暂时隐藏、之后恢复 | 软删除标记 + `UPDATE` | 查询是否都带标记条件 |
| 每次写入自动联动流水 | 触发器 | 失败、重复调用和并发后果 |

本周要按“操作生命周期”切开阅读：插入组先建空表再插入；CSV 组从全新目标表和中转表开始；删除组的三种前提不同；更新组必须先看错误示例的破坏范围；触发器和软删除各自换新库。需要外键的连接先执行 `PRAGMA foreign_keys = ON;`。约束报错、漏 `WHERE` 的更新结果、普通删除与软删除的差异都可能是课堂刻意展示的现象；不要用 `-bail` 或一键串跑把它们当成脚本故障。

## 插入一件藏品

源码：[schemas/insert/schema.sql](../lecture-source/schemas/insert/schema.sql) → [insert0.sql](../lecture-source/insert/insert0.sql)。

课堂使用 Boston MFA 的简化数据库。空结构建好后，先插入单行，再观察主键自动生成和约束报错。一行 `collections` 代表一件藏品，馆内登记号与数据库主键不是同一个概念。

| 字段 | 含义 |
|---|---|
| `id` | SQLite 整数主键，标识这行藏品 |
| `title` | 必填的作品标题 |
| `accession_number` | 必填且唯一的馆内登记号，按文本保存 |
| `acquired` | 购藏日期，允许 NULL |

在全新临时库中，先建课堂表；本节插入示例按顺序执行。

```sql
CREATE TABLE "collections" (
    "id" INTEGER,
    "title" TEXT NOT NULL,
    "accession_number" TEXT NOT NULL UNIQUE,
    "acquired" NUMERIC,
    PRIMARY KEY ("id")
);
```

**INSERT INTO** 指定接收数据的列，VALUES 按列清单的位置对应。显式列清单可以与表定义顺序不同，但每个值必须跟随对应列名；省略列清单时才必须按建表顺序提供全部列。使用显式列名能避免把值误放到别的字段。

```sql
INSERT INTO "collections" ("id", "title", "accession_number", "acquired")
VALUES (1, 'Profusion of flowers', '56.257', '1956-04-12');

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Farmers working at dawn', '11.6152', '1911-08-03');

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Spring outing', '14.76', '1914-01-08');
```

<a href="images/collections-inserted.jpg"><img src="images/collections-inserted.jpg" alt="三件藏品的数据库编号、标题、馆内登记号与购藏日期" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图中 `id` 为 1、2、3，而登记号是独立文本；后两次省略主键，SQLite 自动分配编号。

这里的 `INTEGER PRIMARY KEY` 对应 SQLite 的整数行标识。

编号通常按**当前最大编号加一**自动生成。删掉最高编号后可能再次使用它，不能当成永不复用的业务序号。

`AUTOINCREMENT` 避免自动复用已提交的历史编号，不负责填补被删掉的空号，也不保证绝无跳号。官方笔记问答处容易读成“删除的编号可再复用”；按 SQLite 官方文档，`AUTOINCREMENT` 的目的正是防止复用历史上已删除的 ROWID。

省略列时采用默认值，没有默认值通常为 `NULL`。

显式写 `NULL` 不会要求系统改用该列默认值。`NOT NULL`、`UNIQUE` 等仍会检查。

原始 [insert0.sql](../lecture-source/insert/insert0.sql) 末尾专门演示两次约束报错。

## 批量插入与查询转存

源码：[insert1.sql](../lecture-source/insert/insert1.sql)。

单条 `INSERT` 写多件藏品会重复；课堂把多行放进同一个 VALUES 列表，并观察一条语句内约束失败的后果。

多件新藏品用一个 VALUES 列表写入；每组括号是一行，组与组用逗号分开。

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES
    ('Imaginative landscape', '56.496', NULL),
    ('Peonies and butterfly', '06.1899', '1906-01-01');

SELECT "id", "title", "acquired"
FROM "collections"
ORDER BY "id";
```

现在共五行，第四件的购藏日期是未知的 `NULL`。

默认约束处理下，**同一条批量 INSERT 有一行违反约束，整条语句的插入都撤销**。此前其他成功语句不会因此自动撤销。


### CSV 列与表列必须对齐

源码：[import0](../lecture-source/insert/import/import0/import0.sql)、[import1](../lecture-source/insert/import/import1/import1.sql)。

手写 `INSERT` 不适合导入整份 CSV。课堂先用与目标表列数相同的 CSV 导入，再处理缺少主键的三列 CSV。

`.import` 是 sqlite3 命令行工具的点命令，不是 SQL。

CSV 第一行能否变成列名，取决于目标表是否已经存在。已有表需要明确跳过表头。

从 `week-3/` 运行 `sqlite3 :memory:` 打开一份全新临时库，然后执行：

```text
.read lecture-source/schemas/insert/schema.sql
.import --csv --skip 1 lecture-source/insert/import/import0/mfa.csv collections
```

这份 CSV 有四列，与 `collections` 顺序相同，并带原始 id。不能在前面已经插入五行的库里再导入同一批数据，否则会遇到重复主键或登记号。

没有 id 的三列 CSV，不能直接对齐四列目标表。另开一份全新临时库，先导入中转表：

```text
.read lecture-source/schemas/insert/schema.sql
.import --csv lecture-source/insert/import/import1/mfa.csv temp
```

这里 `temp` 是一个尚不存在的普通表名，导入工具用表头建立三列。

**“中转用途”不代表使用了 `TEMP TABLE`，也不代表断开连接会自动消失。**

再从中转表选三列，插入目标表，让目标表自动生成 id：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
SELECT "title", "accession_number", "acquired"
FROM "temp";

DROP TABLE "temp";
```

INSERT 的列清单与 SELECT 输出按位置配对，列数必须一致。这里不是逐条手工写 VALUES。

CSV 的空字段会导入为空字符串 `''`，不会自动变成 SQL `NULL`。未知日期还需清洗。

[有 id 的 CSV](../lecture-source/insert/import/import0/mfa.csv) · [无 id 的 CSV 与转存脚本](../lecture-source/insert/import/import1/import1.sql)

## 删除前先确定会命中哪些行

源码：[schemas/delete/schema0.sql](../lecture-source/schemas/delete/schema0.sql) → [delete0.sql](../lecture-source/delete/delete0.sql)。

有了数据后，课堂转到删除。**DELETE FROM** 删除符合 WHERE 的整行，不是把某一列清空。省略 WHERE 会清空表中所有行，表结构仍在。

本节使用独立的七行起点：全新临时库中读取 [schemas/delete/schema0.sql](../lecture-source/schemas/delete/schema0.sql)，完整删除演示见[delete0.sql](../lecture-source/delete/delete0.sql)；不要接着前节的 CSV 库运行。

```sql
SELECT "id", "title"
FROM "collections"
WHERE "title" = 'Spring outing';

DELETE FROM "collections"
WHERE "title" = 'Spring outing';

DELETE FROM "collections"
WHERE "acquired" IS NULL;

DELETE FROM "collections"
WHERE "acquired" < '1909-01-01';
```

先查再删能检查条件范围。

最后一条删除 **1909-01-01 之前，不含当天** 的购藏记录。ISO 日期文本在此可以按年月日比较。

运行后只剩 `Profusion of flowers` 与 `Farmers working at dawn`。如果 CSV 保留的是 `''`，`IS NULL` 不会把它选中。

### 删除实体与解除关联

源码：[schemas/delete/schema1.sql](../lecture-source/schemas/delete/schema1.sql) → [delete1.sql](../lecture-source/delete/delete1.sql)。

单表删除可行后，课堂把问题推进到多表：删除艺术家时，`created` 中的关联行怎么办？艺术家与作品是多对多关系，`created` 的一行只代表一条创作归属；删除这条关系，不等于删除两端实体。

| 表 | 字段 | 含义 |
|---|---|---|
| `artists` | `id` | 艺术家主键 |
| `artists` | `name` | 艺术家姓名 |
| `created` | `artist_id` | 关联艺术家编号 |
| `created` | `collection_id` | 关联藏品编号 |

<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="艺术家、创作关联、藏品三张表通过编号连接，未知艺术家的编号三关联藏品一" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

看中间表的 `artist_id = 3`：直接删掉艺术家 3 会让这条关系找不到艺术家。关联列不是标题文本，不能靠同名或显示顺序匹配。

全新库读取 [schemas/delete/schema1.sql](../lecture-source/schemas/delete/schema1.sql) 后，在**同一个连接**执行 `PRAGMA foreign_keys = ON;`。[delete1.sql](../lecture-source/delete/delete1.sql) 会先展示直接删除被拒绝。若需求是只解除关系后删除艺术家，可先清理关联：

```sql
DELETE FROM "created"
WHERE "artist_id" = (
    SELECT "id"
    FROM "artists"
    WHERE "name" = 'Unidentified artist'
);

DELETE FROM "artists"
WHERE "name" = 'Unidentified artist';
```

课堂数据中该名字唯一，因此标量子查询可用于查编号。真实业务优先用已经确认的唯一身份。

删除后艺术家少一行、关联少一行，藏品四行全部保留。

### 把关联处理规则写进外键

源码：[schemas/delete/schema2.sql](../lecture-source/schemas/delete/schema2.sql) → [delete2.sql](../lecture-source/delete/delete2.sql)。

手工先删子行容易遗漏。课堂把处理规则写进外键声明，让数据库在父行删除时执行明确动作。

如果业务规定艺术家消失时其创作关联也失效，可在设计表时声明 `ON DELETE CASCADE`。以下是 [schema2.sql](../lecture-source/schemas/delete/schema2.sql) 的关系表部分，完整操作见[delete2.sql](../lecture-source/delete/delete2.sql)；适用于两张父表已经建立、`created` 尚不存在的环境：

```sql
CREATE TABLE "created" (
    "artist_id" INTEGER,
    "collection_id" INTEGER,
    PRIMARY KEY ("artist_id", "collection_id"),
    FOREIGN KEY ("artist_id") REFERENCES "artists" ("id") ON DELETE CASCADE,
    FOREIGN KEY ("collection_id") REFERENCES "collections" ("id") ON DELETE CASCADE
);
```

外键启用后，删除艺术家会自动删除相应 `created` 行，**不会沿此关系删除作品本身**。

| ON DELETE 动作 | 父行仍被引用时的后果 |
|---|---|
| `NO ACTION` | 默认；不替你清理子行，仍须通过外键检查，通常拒绝删除 |
| `RESTRICT` | 有依赖时立即拒绝 |
| `SET NULL` | 子行保留，引用列置 NULL；列必须允许 NULL |
| `SET DEFAULT` | 引用列置默认值；非 NULL 默认值也必须满足外键 |
| `CASCADE` | 自动删除引用该父行的子行 |

`NO ACTION` 不表示“关闭约束、允许悬空”。

每个新 SQLite 连接都应显式启用外键。本周不展开检查时机的事务细节。

## 更新某列，不改变记录身份

源码：[schemas/update/schema.sql](../lecture-source/schemas/update/schema.sql) → [update0.sql](../lecture-source/update/update0.sql)。

不是所有修正都需要删除重插。课堂用 `UPDATE` 修改创作归属，并先演示漏掉 `WHERE` 会把范围扩大到整表。

**UPDATE ... SET ... WHERE ...** 改变匹配行的指定字段。

`WHERE` 决定哪些行，`SET` 决定变成什么。不要因为只改一列就省略 `WHERE`。

全新库读取 [schemas/update/schema.sql](../lecture-source/schemas/update/schema.sql)，并启用外键。现在要把 `Farmers working at dawn` 的作者从未知艺术家改为 `Li Yin`：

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

`SET` 的子查询找新作者编号，`WHERE` 的子查询找目标作品编号，两者职责不同。

起点的关联 `(3, 1)` 变成 `(1, 1)`，另外三条归属不动。这里并非给 `artists` 改名，也不是新添作品。

[update0.sql](../lecture-source/update/update0.sql) 第一条故意省略 WHERE，会把全部归属改成 Li Yin。应在另一份临时库观察，不能先运行错误示例，再误以为第二条能恢复所有旧归属。

### 清洗文本时保留业务判断

源码：[update1.sql](../lecture-source/update/update1.sql) 与 [votes.csv](../lecture-source/update/votes.csv)。

`UPDATE` 也能清洗导入后的文本。课堂从大小写、空格和拼写入手，但格式归并不能替代业务判断。

CSV 清洗可分为格式统一与语义纠错。

`TRIM` 默认移除两端空格，`UPPER` 把 ASCII 字母转为大写。它们不会判断两个不同标题是否真的代表同一作品。

先在 `lecture-source/update/` 中打开全新临时库，课堂数据见[votes.csv](../lecture-source/update/votes.csv)，完整清洗演示见[update1.sql](../lecture-source/update/update1.sql)。执行以下点命令导入课堂投票：

```text
.mode csv
.import votes.csv votes
```

```sql
UPDATE "votes"
SET "title" = UPPER(TRIM("title"));

UPDATE "votes"
SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FAMERS WORKING AT DAWN';

SELECT "title", COUNT(*) AS "votes"
FROM "votes"
GROUP BY "title"
ORDER BY "votes" DESC, "title";
```

先统一空格和大小写，再纠正已确认的误拼。

这段没有处理完课堂全部误拼，所以不能把统计当作最终清洗结果。

源码后面的 `LIKE` 前缀归并只适用于该小数据集。使用前应先 `SELECT` 检查匹配范围。

若接回前面的 CSV 藏品导入库，清理未知购藏日期可用：

```sql
UPDATE "collections"
SET "acquired" = NULL
WHERE "acquired" = '';
```

只改空字符串，不动有效日期；之后 `IS NULL` 才能按“未知日期”的口径筛选。

## 触发器自动记买卖事件

源码：[schemas/triggers/schema.sql](../lecture-source/schemas/triggers/schema.sql) → [triggers.sql](../lecture-source/triggers/triggers.sql)。

删除和插入若总是需要同时记买卖流水，就容易漏写。课堂用触发器把这条联动规则放进数据库。**触发器**是在某表 INSERT、UPDATE、DELETE 事件发生时自动执行的数据库规则。适合不希望每处业务代码重复记流水的场景，但写入时要同时考虑它引发的变化。

全新库读取 [schemas/triggers/schema.sql](../lecture-source/schemas/triggers/schema.sql)，启用外键，再建流水表：

| 字段 | 含义 |
|---|---|
| `transactions.id` | 流水主键 |
| `transactions.title` | 事件发生时的作品标题快照 |
| `transactions.action` | `sold` 或 `bought` |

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

`OLD` 是变化前的行，`NEW` 是变化后的行。

`DELETE` 只有 `OLD`，`INSERT` 只有 `NEW`，`UPDATE` 两者都有。

SQLite 按受影响的每一行触发，改三行可能记三条流水。`BEGIN ... END` 包住触发器动作，多条动作以分号分隔。

```sql
DELETE FROM "collections"
WHERE "title" = 'Profusion of flowers';

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Profusion of flowers', '56.257', '1956-04-12');

SELECT "title", "action"
FROM "transactions"
ORDER BY "id";
```

结果按顺序记录同一标题的 `sold`、`bought`，只需调用正常的删除和插入语句。

触发器不能把失败的写入变成成功，也不保证外部世界真的发生买卖。这里只记录数据库事件。


## 软删除保留行，查询必须配合

源码：[delete.sql](../lecture-source/delete/soft/delete.sql)。

物理删除和触发记录仍不满足“可能恢复”的需求。课堂改为保留原行、增加 `deleted` 标记，再用 `UPDATE` 表示删除。

如果只是暂时不展示而可能恢复，增加标记，再 UPDATE；真正移除整行才用 DELETE。仍在刚才的藏品库中：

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

物理行仍有四条，可见行三条。软删除不会触发前面只监听 DELETE 的 `sell`。

恢复时把标记改回 0。所有需要隐藏软删除数据的查询都必须带筛选，唯一登记号也仍被原行占用。

课堂列只设 `DEFAULT 0`，并未设 `NOT NULL`，所以显式写 `NULL` 仍合法。

上例 `= 0` 只接受正常标记，原示例 `!= 1` 同样不会选中 `NULL`。

需要严格的二态标记时，应在设计时约束非空与 0／1，而不是假定默认值等于约束。

课堂主路径为[delete.sql](../lecture-source/delete/soft/delete.sql)；[soft_delete.sql](../lecture-source/delete/soft/soft_delete.sql) 是同主题备用版本，二选一运行。

## 复习自测

1. `INSERT INTO ... (columns) VALUES ...` 中，列清单和值的对应关系由什么决定？
2. 省略整数主键时，SQLite 通常如何生成新编号？删除当前最大编号后可能发生什么？
3. `AUTOINCREMENT` 防止复用历史编号，为什么不等于保证连续编号？
4. 一条多行 `INSERT` 中某行违反约束时，本条语句和此前已成功语句分别发生什么？
5. 已有表中导入 CSV 时为什么要跳过表头？没有目标表时表头又有什么用途？
6. CSV 空字段导入后为什么不是 SQL `NULL`？应怎样清洗？
7. `DELETE` 前为什么要先用相同条件 `SELECT`？
8. 删除被外键引用的父行时，`NO ACTION`、`SET NULL`、`CASCADE` 分别带来什么结果？
9. `UPDATE` 中 `WHERE` 和 `SET` 的职责有什么不同？
10. 触发器中 `OLD` 和 `NEW` 分别指向什么？为什么软删除不会触发只监听 `DELETE` 的触发器？
11. 软删除后唯一登记号为什么仍被原行占用？
12. 为什么不能把整个 `lecture-source/` 目录一键串跑？
13. 显式列清单顺序可以不同于表定义顺序吗？值按什么顺序对应？

## 官方资料与许可

- [CS50 SQL Week 3 视频与源码](https://cs50.harvard.edu/sql/weeks/3/)
- [CS50 SQL Lecture 3 完整官方笔记](https://cs50.harvard.edu/sql/notes/3/)
- [SQLite 外键动作](https://www.sqlite.org/foreignkeys.html#fk_actions)
- [SQLite 自动编号与 AUTOINCREMENT](https://www.sqlite.org/autoinc.html)
- [SQLite 触发器](https://www.sqlite.org/lang_createtrigger.html)
- [SQLite CLI 与 CSV 导入](https://www.sqlite.org/cli.html)
- [SQLite TRIM、UPPER 等核心函数](https://www.sqlite.org/lang_corefunc.html)
- [SQLite 默认约束冲突处理](https://www.sqlite.org/lang_conflict.html)
- [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/) · [GFM](https://github.github.com/gfm/)

课程内容与两张原图署名 CS50 / Harvard University，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 及[课程许可页](https://cs50.harvard.edu/sql/license/) 使用。中文说明与示例取舍为本地整理；图片保留原像素，来源及筛选见 [images/README.md](images/README.md)。本文保留写入操作生命周期和课堂源码路径，压缩课程搭建过程和低复习价值问答，不作为官方笔记的 1:1 翻译。
