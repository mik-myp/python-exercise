# Week 3 · Writing（写入与维护）复习讲义

最近更新：2026-11-20

写入语句会改变数据，错误条件也可能阻止或撤销改变。本周承接 [Week 2 的表与约束](../../week-2/notes/note.md)，按新增、修改、删除和自动记录推进；每一步先确认目标行，再观察约束和事务结果。回查用哪种写入可到[方法选择速查](#方法选择速查)。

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

`id` 是数据库主键，用来识别表中的一行；`accession_number` 是馆内登记号，用来表达业务身份。两者不是同一个概念，插入时是否自动生成 `id` 不会替代登记号的业务规则。

`INSERT INTO ... VALUES` 先指定接收数据的列，再按列清单位置对应值；列清单就是这条语句的输入契约：

```sql
INSERT INTO "collections" ("id", "title", "accession_number", "acquired")
VALUES (1, 'Profusion of flowers', '56.257', '1956-04-12');

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Farmers working at dawn', '11.6152', '1911-08-03');
```

显式列清单可以与表定义顺序不同；列和值按清单位置对应。省略列清单时才必须按表定义顺序提供所有值，顺序一错就会把值送进错误的列。

省略 SQLite 的 `INTEGER PRIMARY KEY` 时会自动分配行号。通常从当前最大编号加一；若刚删掉最大编号，新插入可能复用它。`AUTOINCREMENT` 不会自动复用已提交的历史编号，但也不保证连续。官方笔记问答的“重新启用已删除编号”与 SQLite 文档相反；这里讨论的是自动分配，显式提供编号是另一种情况。

<a href="images/collections-inserted.jpg"><img src="images/collections-inserted.jpg" alt="collections 表插入两条藏品记录后的结果，第二条自动生成 id 为 2" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 2. 约束与多行插入

约束在写入完成前检查数据是否满足 schema；报错的作用是阻止不合法状态进入表：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES (NULL, NULL, '1900-01-10');
```

该语句会触发 `NOT NULL` 错误；重复登记号会触发 `UNIQUE` 错误。报错说明待写入值违反 schema，数据库因此拒绝这次写入，不是环境故障。

多行插入用一个 `VALUES` 列表写多组括号：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Imaginative landscape', '56.496', NULL),
       ('Peonies and butterfly', '06.1899', '1906-01-01');
```

SQLite 默认 `ABORT` 冲突处理下，某行违反约束会撤回这一条多行 `INSERT` 已做的修改。这个范围是当前语句，不自动撤回同一事务中之前成功的其他语句；多个语句需要一起成功或回滚时，见 [Week 5 事务](../../week-5/notes/note.md#5-事务与-acid)。

### 3. CSV 导入与查询转存

导入前先核对两件事：目标表是否已存在，CSV 的列顺序是否与目标输入一致。已有目标表、文件首行确实是表头时，用 `--skip 1` 跳过它：

```text
.import --csv --skip 1 mfa.csv collections
```

如果需要的目标结构尚未建立，或目标表比 CSV 多一个自动主键列，直接导入就容易把文件列错配到表列。课堂改用中转表：先按 CSV 形状接收，再选择目标列。下面的 `temp` 尚不存在，SQLite CLI 会用首行生成列名：

```text
.import --csv mfa.csv temp
```

再把同名业务列按顺序转入已有的 `collections`，省略其自动生成的 `id`：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
SELECT "title", "accession_number", "acquired"
FROM "temp";

DROP TABLE "temp";
```

这里的 `INSERT ... SELECT` 复用了查询结果，但仍是一次写入：SELECT 的每列按位置对应前面的目标列清单。确认转存结果后才删除中转表；`temp` 是普通表名，不是 `TEMP TABLE` 关键字。

结构对齐也不等于缺失值语义正确。课堂 `.import` 可把 CSV 空字段导成空字符串，数据库不会自动把它理解为 `NULL`。例如日期空文本需要表示未知时，先检查导入值，再按字段规则清洗：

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


`DELETE FROM 表` 不带 `WHERE` 会删除整表数据，因为它没有目标行筛选。删除前先用相同条件查询：

```sql
SELECT "id", "title"
FROM "collections"
WHERE "title" = 'Spring outing';

DELETE FROM "collections"
WHERE "title" = 'Spring outing';
```

每个新 SQLite 连接都要在事务开始前确认启用外键检查；这是连接状态，不是建表语句写过一次就永久开启：

```sql
PRAGMA foreign_keys = ON;
```

`ON DELETE` 写在**子表的外键约束定义里**，不是写在 `DELETE` 语句中。它规定父行被删除时，引用它的子行如何处理。基本语法形态：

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

读这些动作时，先问“父行删除后，子行还有没有独立意义”，再核对列和外键能否接受结果：

| 动作 | 对子行做什么 | 选择前要确认 |
|---|---|---|
| `NO ACTION` | 不主动清理，仍执行外键检查 | 默认行为；仍被引用时通常拒绝删除 |
| `RESTRICT` | 有依赖时立即拒绝父行删除 | 业务不允许移除仍被引用的对象 |
| `SET NULL` | 保留子行，将引用置 `NULL` | 关联可以未知，且外键列可空 |
| `SET DEFAULT` | 保留子行，将引用置默认值 | 默认对象仍满足外键，不能指向不存在的行 |
| `CASCADE` | 删除引用该父行的子行 | 子行离开父行后不需保留，范围可接受 |

`NO ACTION` 不表示关闭约束或允许悬空引用。官方笔记把 `NO ACTION` 写成“允许删除且什么都不发生”，这与 SQLite 实际行为不符——在 `PRAGMA foreign_keys = ON` 的课堂上，`NO ACTION` 的删除同样被拒绝（课堂源码 `delete1.sql` 的报错正是 `FOREIGN KEY constraint failed`）。级联删除只沿声明的关系传播，不会自动删除业务上相关的所有表；动作的范围由外键定义决定。

本例 `created` 一行是一条艺术家与藏品的关联。删除艺术家时，CASCADE 删除的是引用他的 `created` 行，不是这些行另一端的藏品；藏品本身仍在 `collections`。先明确子表一行的含义，才能判断级联到底删除了什么。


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

`SET` 的子查询找新作者编号；`WHERE` 的子查询定位目标作品。先用同一条件查出预期改动的记录；只有真的要改全表才省略 `WHERE`。若名称可能重复，先查清并使用具体 ID，不能让标量子查询自行取第一行。课堂源码中的漏 `WHERE` 示例会扩大影响范围，应在临时库观察；`SET` 决定改成什么，`WHERE` 决定哪些行会改。

#### 用 `UPDATE` 清洗投票数据

课堂的 `votes.csv` 中，同一作品可能带空格或拼写差异。`trim()` 去掉文本两端空格，`upper()` 转大写；它们只处理可观察的文本格式，不能判断两个标题是不是同一作品。

下面片段依赖已导入的 `votes` 表，先观察再修改：

```sql
SELECT "title", COUNT(*) FROM "votes" GROUP BY "title";

UPDATE "votes" SET "title" = trim("title");
UPDATE "votes" SET "title" = upper("title");

UPDATE "votes" SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" = 'FAMERS WORKING AT DAWN';

SELECT "title", COUNT(*) FROM "votes" GROUP BY "title";
```

前两条有意处理全表，所以不写 `WHERE`；拼写修正则只匹配已确认的错词。完整的逐步清洗见 [update1.sql](../lecture-source/update/update1.sql)。其中 `LIKE 'Profusion %'` 不匹配单独的 `Profusion`；不能因为脚本跑完，就认为所有标题都已统一。最后的聚合用于核对实际留下了哪些写法，说明“语句执行成功”和“数据已达到目标”是两件事。

### 6. 触发器

基本语法形态：

```text
CREATE TRIGGER 触发器名
[BEFORE | AFTER] [INSERT | UPDATE | DELETE]
ON 表名
[FOR EACH ROW]
[WHEN 条件]
BEGIN
    语句;
END;
```


触发器把某个表上的 `INSERT`、`UPDATE`、`DELETE` 事件连接到另一组 SQL；`BEFORE` 表示行操作之前，`AFTER` 表示之后。下面续接已建立的 `collections` 表：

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

创建触发器只登记规则，还没有买入或卖出流水。沿用[课堂触发器演示](../lecture-source/triggers/triggers.sql)，在仍有这件藏品的独立练习副本里执行：

```sql
DELETE FROM "collections"
WHERE "title" = 'Profusion of flowers';

INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Profusion of flowers', '56.257', '1956-04-12');
```

第一次操作删除旧行，`sell` 在删除前用 `OLD.title` 写入 `sold`；第二次插入新行，`buy` 在插入后用 `NEW.title` 写入 `bought`。触发器可读哪些值，先由事件决定，再看它在行操作前还是后执行：

| 事件 | `OLD` | `NEW` |
|---|---|---|
| `DELETE` | 待删除行的值 | 不适用 |
| `INSERT` | 不适用 | 待插入或已插入行的值，取决于触发时机 |
| `UPDATE` | 修改前的值 | 本次修改后的值 |

SQLite 按受影响行触发。本例每条语句命中一行，各产生一条流水；若一次删除命中三行，就会逐行执行卖出触发器，不是整条 DELETE 只记一次。

流水与原语句处于同一事务，回滚时也一起撤回。核对时应分别看藏品是否存在、流水的动作以及事务是否提交；看到触发体中的 INSERT，不能证明流水已永久保存，更不能证明馆外确实发生过买卖。

另外，`UPDATE OF 列名` 只看列是否出现在 `SET` 中，不保证新旧值不同；需要“值变化才记录”时，还要明确条件。视图上的替代操作由 [Week 4 的 `INSTEAD OF`](../../week-4/notes/note.md#6-软删除视图与-instead-of)继续说明。

### 7. 软删除

物理删除移除整行；软删除保留原行，用标记表示不可见。它改变的是后续查询的可见性，不是把数据从表中移走：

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

这个操作实际执行的是 UPDATE：物理行仍在，唯一登记号仍被占用，也不会触发只监听 DELETE 的卖出触发器。要恢复该行，可把标记改回 `0`；要隐藏它，各查询入口都必须使用约定的过滤条件。

官方笔记使用 `deleted != 1`，本节使用 `deleted = 0`。如果列只允许 0、1，二者得到同一可见集合；但这里的 `DEFAULT 0` 没有限制其他输入。下面是假设值的条件对照，不是课堂库现有标记的清单：

| `deleted` 的值 | `deleted = 0` | `deleted != 1` |
|---|---|---|
| `0` | 保留 | 保留 |
| `1` | 排除 | 排除 |
| `NULL` | 排除：条件为未知 | 排除：条件为未知 |
| `2` | 排除 | 保留 |

默认值处理的是省略列，不是拒绝显式 NULL 或限定为两种状态。读回结果时要同时核对物理行与可见集合，不能把“被查询隐藏”当成已经删除。

若隐私或合规要求真正删除数据，软删除不能替代物理删除；视频最后提到的 GDPR 和“被遗忘权”正属于这种需要按业务与合规判断的场景。写入演示必须使用临时库或数据库副本；源码状态和运行方式见[课堂源码说明](../lecture-source/README.md)。视图接续见 [Week 4](../../week-4/notes/note.md)，是否安排学习以[学习路线](../../../../学习路线.md)为准。

### 8. 写入语句书写顺序

| 语句 | 书写顺序 | 特别注意 |
|---|---|---|
| `INSERT` | 表名 → 列清单 → `VALUES` → 值组 | 列和值按位置对应 |
| `UPDATE` | 表名 → `SET` → `WHERE` | 先写“改成什么”，再用 `WHERE` 定位 |
| `DELETE` | 表名前有 `FROM` → `WHERE` | 无 `WHERE` 会删除整表数据 |
| `CREATE TRIGGER` | 名称 → 时机和事件 → 表 → 触发体 | 触发体在 `BEGIN ... END` 中 |
| 软删除 | 加标记列 → `UPDATE` 标记 → 查询过滤 | 它是一组操作，不是新删除关键字 |

执行任何修改前，先用相同条件 `SELECT` 确认目标行。

这条检查在触发器和软删除中尤其重要：执行 `UPDATE` 后，`rowcount` 或命令成功只说明语句完成，不说明查询入口已经按预期隐藏了数据，也不说明触发器只处理了一行。修改后再用原来的业务条件查询一次，分别核对可见结果、物理行和流水记录。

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
| 触发器流水 vs独立日志 | 流水随原事务回滚；有流水写入语句不等于已永久保存 |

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
