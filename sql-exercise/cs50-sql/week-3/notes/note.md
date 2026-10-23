# Week 3 · 写入与维护数据

查询决定“读到哪些行”，写入则决定“哪些行发生什么变化”。

先确认一行的含义、定位条件与关联约束，再选择 `INSERT`、`DELETE` 或 `UPDATE`。

触发器负责把某种写入自动联动到其他表。

## 插入一件藏品

课堂使用 Boston MFA 的简化数据库。一行 `collections` 代表一件藏品，馆内登记号与数据库主键不是同一个概念。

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

**INSERT INTO** 指定接收数据的列，VALUES 按列清单的位置对应；显式列名能避免把值误放到别的字段。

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

`AUTOINCREMENT` 避免自动复用已提交的历史编号，不负责填补被删掉的空号，也不保证绝无跳号。

省略列时采用默认值，没有默认值通常为 `NULL`。

显式写 `NULL` 不会要求系统改用该列默认值。`NOT NULL`、`UNIQUE` 等仍会检查。

原始 [insert0.sql](../lecture-source/insert/insert0.sql) 末尾专门演示两次约束报错。

## 批量插入与查询转存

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

[批量插入源码](../lecture-source/insert/insert1.sql)

### CSV 列与表列必须对齐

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

**DELETE FROM** 删除符合 WHERE 的整行，不是把某一列清空。省略 WHERE 会清空表中所有行，表结构仍在。

本节使用独立的七行起点：全新临时库中读取 [schemas/delete/schema0.sql](../lecture-source/schemas/delete/schema0.sql)，不要接着前节的 CSV 库运行。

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

艺术家与作品是多对多关系，`created` 的一行只代表一条创作归属；删除这条关系，不等于删除两端实体。

| 表 | 字段 | 含义 |
|---|---|---|
| `artists` | `id` | 艺术家主键 |
| `artists` | `name` | 艺术家姓名 |
| `created` | `artist_id` | 关联艺术家编号 |
| `created` | `collection_id` | 关联藏品编号 |

<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="艺术家、创作关联、藏品三张表通过编号连接，未知艺术家的编号三关联藏品一" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

看中间表的 `artist_id = 3`：直接删掉艺术家 3 会让这条关系找不到艺术家。关联列不是标题文本，不能靠同名或显示顺序匹配。

全新库读取 [schemas/delete/schema1.sql](../lecture-source/schemas/delete/schema1.sql) 后，在**同一个连接**执行 `PRAGMA foreign_keys = ON;`。直接删除仍被引用的艺术家会被拒绝；若需求是只解除关系后删除艺术家，可先清理关联：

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

如果业务规定艺术家消失时其创作关联也失效，可在设计表时声明 `ON DELETE CASCADE`。以下是 [schema2.sql](../lecture-source/schemas/delete/schema2.sql) 的关系表部分，适用于两张父表已经建立、`created` 尚不存在的环境：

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

CSV 清洗可分为格式统一与语义纠错。

`TRIM` 默认移除两端空格，`UPPER` 把 ASCII 字母转为大写。它们不会判断两个不同标题是否真的代表同一作品。

先在 `lecture-source/update/` 中打开全新临时库，执行以下点命令导入课堂投票：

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

**触发器**是在某表 INSERT、UPDATE、DELETE 事件发生时自动执行的数据库规则。适合不希望每处业务代码重复记流水的场景，但写入时要同时考虑它引发的变化。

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

[完整触发器演示](../lecture-source/triggers/triggers.sql)

## 软删除保留行，查询必须配合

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

[软删除源码](../lecture-source/delete/soft/soft_delete.sql)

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

课程内容与两张原图署名 CS50 / Harvard University，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 及[课程许可页](https://cs50.harvard.edu/sql/license/) 使用。中文说明与示例取舍为本地整理；图片保留原像素，来源及筛选见 [images/README.md](images/README.md)。
