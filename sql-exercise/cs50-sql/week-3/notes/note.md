# Week 3 · Writing（写入与维护）复习讲义

最近更新：2026-11-17

这份讲义用于看完 Week 3 视频后的复盘。主线是：根据新增、修改、移除、隐藏和自动记录五类需求，选择 `INSERT`、`UPDATE`、`DELETE`、软删除或触发器，并在写入前确认目标行和约束。

本页用 SQLite 专用练习库。各节所需的数据、快照和导入文件见[课堂源码说明](../lecture-source/README.md)；下文标注的失败语句用于观察约束，不能合成一个无错运行的脚本。

## 课堂主线

### 1. 插入与自动编号

基本语法形态：

```text
INSERT INTO 表名 (列清单)
VALUES (第一行值), (第二行值), ...;
```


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

`INSERT INTO ... VALUES` 指定接收数据的列，值按列清单位置对应：

```sql
INSERT INTO "collections" ("id", "title", "accession_number", "acquired")
VALUES (1, 'Profusion of flowers', '56.257', '1956-04-12');

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Farmers working at dawn', '11.6152', '1911-08-03');
```

显式列清单可以与表定义顺序不同；列和值按清单位置对应。省略列清单时才必须按表定义顺序提供所有值。

省略 SQLite 的 `INTEGER PRIMARY KEY` 时会自动分配行号。通常从当前最大编号加一；若刚删掉最大编号，新插入可能复用它。`AUTOINCREMENT` 不会自动复用已提交的历史编号，但也不保证连续。官方笔记问答的“重新启用已删除编号”与 SQLite 文档相反；这里讨论的是自动分配，显式提供编号是另一种情况。

<a href="images/collections-inserted.jpg"><img src="images/collections-inserted.jpg" alt="collections 表插入两条藏品记录后的结果，第二条自动生成 id 为 2" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 2. 约束与多行插入

约束是数据进入表前的护栏：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES (NULL, NULL, '1900-01-10');
```

该语句会触发 `NOT NULL` 错误；重复登记号会触发 `UNIQUE` 错误。报错说明语句违反 schema，不是环境故障。

多行插入用一个 `VALUES` 列表写多组括号：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Imaginative landscape', '56.496', NULL),
       ('Peonies and butterfly', '06.1899', '1906-01-01');
```

SQLite 默认 `ABORT` 冲突处理下，某行违反约束会撤回这一条多行 `INSERT` 已做的修改。它不自动撤回同一事务中之前成功的其他语句；多个语句需要一起成功或回滚时，见 [Week 5 事务](../../week-5/notes/note.md#5-事务与-acid)。

### 3. CSV 导入与查询转存

已有目标表时，CSV 第一行通常是表头，应跳过：

```text
.import --csv --skip 1 mfa.csv collections
```

若 CSV 没有目标表，或目标表有自动主键而 CSV 缺少对应列，可先进中转表。下面 `temp` 尚不存在时，SQLite CLI 用首行生成列名：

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

课堂 `.import` 可把 CSV 空字段导成空字符串，不应自动视为 SQL `NULL`。要表达缺失，先查导入结果，再按字段规则清洗：

```sql
UPDATE "collections"
SET "acquired" = NULL
WHERE "acquired" = '';
```

### 4. 删除与外键动作

基本语法形态：

```text
DELETE FROM 表名
[WHERE 条件];
```


`DELETE FROM 表` 不带 `WHERE` 会删除整表数据。删除前先用相同条件查询：

```sql
SELECT "id", "title"
FROM "collections"
WHERE "title" = 'Spring outing';

DELETE FROM "collections"
WHERE "title" = 'Spring outing';
```

每个新 SQLite 连接都要显式启用外键：

```sql
PRAGMA foreign_keys = ON;
```

`ON DELETE` 写在**子表的外键约束定义里**，不是写在 `DELETE` 语句中。基本语法形态：

```text
CREATE TABLE 子表 (
    ...,
    FOREIGN KEY (子表外键列)
        REFERENCES 父表 (被引用列)
        ON DELETE [NO ACTION | RESTRICT | SET NULL | SET DEFAULT | CASCADE]
);
```

例如，若删除艺术家时应连带删除该艺术家与藏品的关系行：

```sql
CREATE TABLE "created" (
    "artist_id" INTEGER,
    "collection_id" INTEGER,
    PRIMARY KEY ("artist_id", "collection_id"),
    FOREIGN KEY ("artist_id") REFERENCES "artists" ("id")
        ON DELETE CASCADE,
    FOREIGN KEY ("collection_id") REFERENCES "collections" ("id")
        ON DELETE CASCADE
);
```

常见 `ON DELETE` 动作：

| 动作 | 父行仍被引用时 |
|---|---|
| `NO ACTION` | 默认；不清理子行，仍须通过外键检查，通常拒绝删除 |
| `RESTRICT` | 有依赖时立即拒绝 |
| `SET NULL` | 子行保留，引用列置 `NULL` |
| `SET DEFAULT` | 引用列置默认值；默认值也必须满足外键 |
| `CASCADE` | 自动删除引用该父行的子行 |

`NO ACTION` 不表示关闭约束或允许悬空引用。官方笔记把 `NO ACTION` 写成“允许删除且什么都不发生”，这与 SQLite 实际行为不符——在 `PRAGMA foreign_keys = ON` 的课堂上，`NO ACTION` 的删除同样被拒绝（课堂源码 `delete1.sql` 的报错正是 `FOREIGN KEY constraint failed`）。级联删除只沿声明的关系传播，不会自动删除业务上相关的所有表。

选择时先问子行的业务意义：

| 业务情况 | 可考虑 |
|---|---|
| 子行离开父行后没有保留意义 | `CASCADE` |
| 子行仍应保留，只是关联暂时未知 | `SET NULL`，且子表外键列必须允许 `NULL` |
| 不允许删除仍被引用的父行 | `NO ACTION` 或 `RESTRICT` |
| 引用应回到默认对象 | `SET DEFAULT`，且默认值必须真实满足外键 |


<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="created 表通过 artist_id 和 collection_id 连接艺术家与藏品" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 5. 更新

基本语法形态：

```text
UPDATE 表名
SET 列 = 新值
[WHERE 条件];
```


`UPDATE ... SET ... WHERE` 修改匹配行的指定字段：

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

`SET` 的子查询找新作者编号；`WHERE` 的子查询定位目标作品。先用同一条件查出预期改动的记录；只有真的要改全表才省略 `WHERE`。若名称可能重复，先查清并使用具体 ID，不能让标量子查询自行取第一行。课堂源码中的漏 `WHERE` 示例会扩大影响范围，应在临时库观察。

#### 用 `UPDATE` 清洗投票数据

课堂源码还演示了一个官方网页笔记未单独展开的数据清洗流程：把 `votes.csv` 导入 `votes` 表后，先观察按标题聚合的结果，再逐步统一标题写法。

```sql
-- 清洗前先观察：哪些写法会被当成不同标题？
SELECT "title", COUNT("title")
FROM "votes"
GROUP BY "title";

-- 全表统一去掉两端空格、再统一大写
UPDATE "votes" SET "title" = trim("title");
UPDATE "votes" SET "title" = upper("title");

-- 先修正已确认的完整拼写
UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FARMERS WORKING';

UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FAMERS WORKING AT DAWN';

-- 对已检查过的前缀范围做统一
UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" LIKE 'Fa%';

UPDATE "votes" SET "title" = 'IMAGINATIVE LANDSCAPE'
WHERE "title" LIKE 'Imag%';

UPDATE "votes" SET "title" = 'PROFUSION OF FLOWERS'
WHERE "title" LIKE 'Profusion %';

-- 清洗后重新聚合，确认还有没有未统一的写法
SELECT "title", COUNT("title")
FROM "votes"
GROUP BY "title";
```

前两条 `UPDATE` 没写 `WHERE`，因为它们有意处理全部投票行；若业务口径要求小写，也可把 `upper` 换成 `lower`，但同一批清洗应使用统一口径。之后的修正必须先用 `SELECT` 检查匹配范围。课堂脚本的 `LIKE 'Profusion %'` 不能匹配单独的 `Profusion`，所以源码演示并不等于已经清洗完所有数据；真实清洗应以清洗后的聚合结果为准。

### 6. 触发器

基本语法形态：

```text
CREATE TRIGGER 触发器名
[BEFORE | AFTER | INSTEAD OF] 事件
ON 表名
[FOR EACH ROW]
[WHEN 条件]
BEGIN
    语句;
END;
```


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

`UPDATE OF 列名` 看该列是否出现在 `SET` 中，不代表值真的改变；要记录前后值不同的事件，还要比较 `OLD` 和 `NEW`，可空值用能分辨 `NULL` 的比较。触发器体可以写多条语句，它记录的是数据库事件，不证明馆外真的发生买卖。

### 7. 软删除

物理删除移除整行；软删除保留原行，用标记表示不可见：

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

- 物理行仍在，可把标记改回 `0` 恢复；
- 所有需要隐藏该数据的查询都必须带条件；
- 唯一登记号仍被原行占用；
- 只监听 `DELETE` 的触发器不会触发；
- `DEFAULT 0` 不等于 `NOT NULL`，显式写入 `NULL` 仍可能合法；
- 官方笔记用 `WHERE "deleted" != 1`。两种写法都会排除 `NULL`；若允许其他整数，`!= 1` 会保留诸如 `2` 的行，而 `= 0` 只保留明确标为未删除的行。标记应表达约定的两种状态。

若隐私或合规要求真正删除数据，软删除不能替代物理删除；视频最后提到的 GDPR 和“被遗忘权”正属于这种需要按业务与合规判断的场景。写入演示必须使用临时库或数据库副本；源码状态和运行方式见[课堂源码说明](../lecture-source/README.md)。视频结尾预告的视图属于 Week 4，Week 4～6 在路线 2.1 中默认选学不排期，不作为进入 ORM 前置；只有 Week 5 的事务与竞态选段会在 S7 前成为必补前置。

### 8. 写入语句书写顺序

| 语句 | 书写顺序 | 特别注意 |
|---|---|---|
| `INSERT` | 表名 → 列清单 → `VALUES` → 值组 | 列和值按位置对应 |
| `UPDATE` | 表名 → `SET` → `WHERE` | 先写“改成什么”，再用 `WHERE` 定位 |
| `DELETE` | 表名前有 `FROM` → `WHERE` | 无 `WHERE` 会删除整表数据 |
| `CREATE TRIGGER` | 名称 → 时机和事件 → 表 → 触发体 | 触发体在 `BEGIN ... END` 中 |
| 软删除 | 加标记列 → `UPDATE` 标记 → 查询过滤 | 它是一组操作，不是新删除关键字 |

执行任何修改前，先用相同条件 `SELECT` 确认目标行。

## 方法选择速查


### 1. 先读题四问

```text
这是新增、修改、移除，还是隐藏？
目标表的一行是什么？
用什么条件准确定位目标行？
约束、外键或既有数据会阻止什么？
```

### 2. 选择主结构

```text
A. 新增完整事实 → INSERT
B. 批量导入外部文件 → 中转表 + INSERT ... SELECT
C. 修改已有字段 → UPDATE ... SET ... WHERE
D. 永久移除行 → DELETE ... WHERE
E. 暂时隐藏且可能恢复 → 加标记列，用 UPDATE 软删除
F. 写入时自动记流水或同步表 → TRIGGER
G. 删除会影响被引用父行 → 先判断 ON DELETE 动作
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| 数据库主键 vs业务编号 | 前者标识数据库行；后者是业务含义上的登记号 |
| 普通整数主键 vs `AUTOINCREMENT` | 后者防止复用已提交历史编号，但不保证连续 |
| 多行 `INSERT` vs事务 | 前者是单语句级原子性；后者组合多个语句 |
| CSV 空字段 vs `NULL` | 导入不自动赋予缺失语义；需要时显式清洗 |
| `SET` vs `WHERE` | 前者决定变成什么；后者决定哪些行变化 |
| `DELETE` vs软删除 | 前者移除物理行；后者保留行并改变可见性标记 |
| `NO ACTION` vs关闭外键 | `NO ACTION` 仍执行外键检查 |
| `CASCADE` vs删除所有相关数据 | 只沿声明的外键动作传播 |
| `OLD` vs `NEW` | 前者是变化前；后者是变化后 |
| 触发器 vs约束修复 | 触发器不能把违规写入变成成功 |

### 4. 两个完整决策样例

#### 样例 1：新增一件藏品，但不知道数据库编号

- 读题：新增一行 `collections`；登记号是业务必填字段；数据库主键可自动生成。
- 推理：显式列出业务列，省略 `id`，让 SQLite 生成整数主键。
- 结论：使用带列清单的 `INSERT`，不手写编号。

#### 样例 2：把某件藏品的作者改为另一位已有艺术家

- 读题：修改的是 `created` 关系行中的 `artist_id`；目标藏品由标题定位；新作者由姓名定位。
- 推理：先用 `WHERE` 子查询限定目标关系，再用 `SET` 子查询取得新作者编号。
- 结论：使用精确 `UPDATE`。执行前先用相同条件 `SELECT` 确认会命中哪些行。

## 来源

- [CS50 SQL · Week 3 官方视频](https://cs50.harvard.edu/sql/weeks/3/)
- [CS50 SQL · Week 3 官方笔记](https://cs50.harvard.edu/sql/notes/3/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · Foreign Key Actions](https://www.sqlite.org/foreignkeys.html#fk_actions)
- [SQLite · AUTOINCREMENT](https://www.sqlite.org/autoinc.html)
- [SQLite · CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html)
- [SQLite · CLI 与 CSV 导入](https://www.sqlite.org/cli.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
