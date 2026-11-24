# Week 3 · Writing（写入与触发器）

最近更新：2026-11-24

写入语句会真实改动数据。动手前先确认**改哪张表、凭什么条件定位目标行、约束与外键会引发什么连锁反应**。做题回查可直接跳到 [方法选择速查](#方法选择速查)。

> **前置与准备**：承接 [Week 2 表结构与约束](../../week-2/notes/note.md)。所有增删改与导入实验务必在 `/tmp` 或独立副本库中执行，切勿污染原始随题库；课堂各脚本的起点与刻意报错说明见 [课堂源码说明](../lecture-source/README.md)。

---

## 1. `INSERT`、列清单契约与自动编号

课堂以波士顿美术馆（MFA）藏品表为例（一行是一件馆藏作品）：

```sql
CREATE TABLE "collections" (
    "id" INTEGER,
    "title" TEXT NOT NULL,
    "accession_number" TEXT NOT NULL UNIQUE,
    "acquired" NUMERIC,
    PRIMARY KEY ("id")
);
```

- **`id` vs `accession_number`**：`id` 是数据库内部行主键；`accession_number`（馆藏登记号，如 `'56.257'`）是业务唯一标识。自动生成 `id` 不能替代对业务登记号加 `NOT NULL UNIQUE`。

`INSERT INTO ... VALUES` 显式写出目标列清单，按位置与值一一对应：

```sql
-- 显式给出 id
INSERT INTO "collections" ("id", "title", "accession_number", "acquired")
VALUES (1, 'Profusion of flowers', '56.257', '1956-04-12');

-- 省略 id：由 SQLite 自动分配下一行号（此处生成 2）
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Farmers working at dawn', '11.6152', '1911-08-03');
```

<a href="images/collections-inserted.jpg"><img src="images/collections-inserted.jpg" alt="collections 表插入两条藏品记录后的结果，第二条自动生成 id 为 2" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

**两个关键细节（含官方笔记纠偏）**：

- **永远显式写列清单**：省略列清单时必须严格按建表列顺序提供全部列值，表结构一旦调整极易错位写串。
- **`INTEGER PRIMARY KEY` vs `AUTOINCREMENT`**：在 SQLite 中，省略 `INTEGER PRIMARY KEY` 默认取当前最大行号 + 1（若刚删掉最大号，新行可能复用该号）。加上 `AUTOINCREMENT` 的作用是**禁止自动复用已提交删除过的历史行号**（注：官方网页笔记问答误写成了“复用已删行号”，实际恰好相反；且遇到回滚或手工指定 ID 时仍可能跳号，不保证绝对连续）。

---

## 2. 约束拦截与多行批量 `INSERT`

一次 `INSERT` 可以在 `VALUES` 后跟多组括号批量写入：

```sql
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES ('Imaginative landscape', '56.496', NULL),
       ('Peonies and butterfly', '06.1899', '1906-01-01');
```

违反 `NOT NULL` 或 `UNIQUE` 时（见课堂 `insert0.sql`），数据库会在落盘前直接报错拦截：

```sql
-- 触发 NOT NULL constraint failed: collections.title
INSERT INTO "collections" ("title", "accession_number", "acquired")
VALUES (NULL, NULL, '1900-01-10');
```

> **原子回滚范围**：在 SQLite 默认 `ABORT` 策略下，单条多行 `INSERT` 中只要有 1 行违反约束，**整条 `INSERT` 语句已插入的行会全部撤回**；但同一连接里**此前已经独立执行成功的语句不会回滚**（跨多条语句同生共死需使用显式事务 `BEGIN ... COMMIT / ROLLBACK`）。

---

## 3. CSV 导入与 `INSERT ... SELECT` 中转清洗

导入外部 CSV 前，先核对**目标表的列数和顺序是否与 CSV 完全一致**：

### 场景 A：CSV 已包含全部列（含 `id`）且目标表已建好

用 SQLite 点命令 `.import` 导入，加 `--skip 1` 跳过首行表头（见 `insert/import/import0/`）：

```text
.import --csv --skip 1 mfa.csv collections
```

### 场景 B：CSV 不含自增主键 `id`（列数与目标表不同）

直接往 `collections` 导会导致列错位。标准做法是**先导入不存在的临时中转表，再用 `INSERT ... SELECT` 搬运业务列**：

```text
-- 1. temp 表不存在时，SQLite CLI 自动用 CSV 首行表头创建 temp 表并导入数据
.import --csv mfa.csv temp
```

```sql
-- 2. 只挑选业务列写入正式表，让 collections 自动生成 id
INSERT INTO "collections" ("title", "accession_number", "acquired")
SELECT "title", "accession_number", "acquired"
FROM "temp";

-- 3. 核对无误后清理中转表（这里的 temp 只是普通表名，不是 TEMP 关键字）
DROP TABLE "temp";
```

### 导入后的必查坑点：空字符串 `''` ≠ `NULL`

`.import` 会把 CSV 里的空单元格（如 `56.496,` 末尾）导成**空字符串 `''`**，而不会自动变成 `NULL`。表示“日期未知”时必须显式清洗：

```sql
UPDATE "collections"
SET "acquired" = NULL
WHERE "acquired" = '';
```

> **源码避坑提醒**：官方源码包中有几份带清表逻辑的旧版脚本把语法误写成了 `CREATE TABLE "x" IF NOT EXISTS (...)`（正确位置是 `CREATE TABLE IF NOT EXISTS "x" (...)`），练习时按 [课堂源码说明](../lecture-source/README.md) 使用 `schemas/` 下的正确版本。

---

## 4. `DELETE` 与外键 `ON DELETE` 动作

`DELETE FROM 表名` **一旦漏写 `WHERE` 会清空整张表**。养成铁律：删除前先用一模一样的 `WHERE` 跑一遍 `SELECT` 核对命中行：

```sql
-- 1. 先查即将被删的是哪几行
SELECT "id", "title" FROM "collections" WHERE "title" = 'Spring outing';

-- 2. 确认无误后再删（更多条件示例见 delete0.sql：IS NULL、< '1909-01-01'）
DELETE FROM "collections" WHERE "title" = 'Spring outing';
```

### 外键约束下的删除与五种 `ON DELETE` 动作

在多表库（`artists` ↔ `created` ↔ `collections`）中，先确保当前连接已开启外键检查：

```sql
PRAGMA foreign_keys = ON;
```

<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="created 表通过 artist_id 和 collection_id 连接艺术家与藏品" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

当父表记录（如某位艺术家）仍被子表 `created` 引用时，默认删除会直接报 `FOREIGN KEY constraint failed`（见 `delete1.sql`；需先删子表关联行，或配置 `ON DELETE` 策略）。

`ON DELETE` 声明在**子表的外键定义上**（见 `schemas/delete/schema2.sql`）：

```sql
CREATE TABLE "created" (
    "artist_id" INTEGER,
    "collection_id" INTEGER,
    PRIMARY KEY ("artist_id", "collection_id"),
    FOREIGN KEY ("artist_id") REFERENCES "artists" ("id") ON DELETE CASCADE,
    FOREIGN KEY ("collection_id") REFERENCES "collections" ("id") ON DELETE CASCADE
);
```

五种外键动作对照（**含官方笔记纠偏**）：

| `ON DELETE` 动作 | 父行被删时对子行做什么 | 关键前提与纠偏 |
|---|---|---|
| `NO ACTION`（默认） | 不自动改子行，语句结束前检查外键 | **只要仍有子行引用就报错拒绝**（官方网页笔记误写为“允许删除”，与 SQLite 实测相反） |
| `RESTRICT` | 发现子行引用立即报错拒绝删除 | 比 `NO ACTION` 更早拦截（不受延迟外键影响） |
| `SET NULL` | 保留子行，把子表外键列改为 `NULL` | 子表外键列**不能有 `NOT NULL` 约束**（且不处于复合主键中） |
| `SET DEFAULT` | 保留子行，把子表外键列改为 `DEFAULT` 值 | 默认值本身在父表中必须真实存在 |
| `CASCADE` | 自动连带删除引用该父行的子行 | **只沿声明了 `CASCADE` 的子表传播** |

> **看清 `CASCADE` 的真实波及范围**：删除 `artists` 中的某位画家时，`CASCADE` 只删掉 `created` 关联表里属于他的署名行，**绝不会顺手把另一端 `collections` 里的画作实体删掉**。

---

## 5. `UPDATE`：精确修改与脏数据清洗

`UPDATE` 由 `SET`（改成什么）和 `WHERE`（改哪些行）组成；**漏写 `WHERE` 会把全表每一行都覆写掉**（见课堂反例 `update0.sql` 第一条）。

### 结合子查询修改关联归属

把《Farmers working at dawn》的作者从佚名改为 `'Li Yin'`：

```sql
UPDATE "created"
SET "artist_id" = (
    SELECT "id" FROM "artists" WHERE "name" = 'Li Yin'
)
WHERE "collection_id" = (
    SELECT "id" FROM "collections" WHERE "title" = 'Farmers working at dawn'
);
```

- **标量子查询前提**：若同名画家或同名作品可能不止一条，先查出明确主键 `id` 再改，不能赌标量子查询取首行。

### 批量清洗文本脏数据（`votes.csv`）

课堂 `update1.sql` 演示了对投票表先用内置标量函数全表规整空白与大小写，再按模式定向纠错：

```sql
-- 1. 清洗前先分组摸底有哪些脏写法
SELECT "title", COUNT(*) FROM "votes" GROUP BY "title";

-- 2. 全表去首尾空白并转大写（此处有意改全表，不写 WHERE）
UPDATE "votes" SET "title" = trim("title");
UPDATE "votes" SET "title" = upper("title");

-- 3. 针对具体拼写错误定向归并
UPDATE "votes"
SET "title" = 'FARMERS WORKING AT DAWN'
WHERE "title" LIKE 'FAMERS%';

-- 4. 清洗后必须再次 GROUP BY 复核剩余分组！
SELECT "title", COUNT(*) FROM "votes" GROUP BY "title";
```

> **清洗底线**：SQL 执行成功不等于脏数据已彻底归并——例如课堂脚本写 `WHERE "title" LIKE 'Profusion %'`（末尾带空格），就不会命中单独拼成 `'PROFUSION'` 的票。每轮 `UPDATE` 前后都要用 `GROUP BY` 核查。

---

## 6. 触发器（`CREATE TRIGGER`）

触发器让数据库在某张表发生 `INSERT` / `UPDATE` / `DELETE` 时，自动联动执行一段 SQL（如写审计流水、同步冗余统计）。

课堂 `triggers.sql` 在藏品删除前自动记一笔 `'sold'`，新增后自动记一笔 `'bought'`：

```sql
CREATE TABLE "transactions" (
    "id" INTEGER,
    "title" TEXT,
    "action" TEXT,
    PRIMARY KEY ("id")
);

CREATE TRIGGER "sell"
BEFORE DELETE ON "collections"
FOR EACH ROW
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (OLD."title", 'sold');
END;

CREATE TRIGGER "buy"
AFTER INSERT ON "collections"
FOR EACH ROW
BEGIN
    INSERT INTO "transactions" ("title", "action")
    VALUES (NEW."title", 'bought');
END;
```

### `OLD` 与 `NEW` 在三种事件下的可用性

| 触发事件 | `OLD.列名` | `NEW.列名` |
|---|---|---|
| `INSERT` | 不可用 | 新插入行的值 |
| `DELETE` | 被删除行的值 | 不可用 |
| `UPDATE` | 修改前的旧值 | 修改后的新值 |

**触发器的四个关键边界**：

1. **逐行触发**：SQLite 触发器按受影响的行数逐行执行（一次 `DELETE` 删了 3 行，就会插入 3 条 `'sold'` 流水；`FOR EACH ROW` 可省略，默认即逐行）。
2. **同事务共进退**：触发器里的语句与原写入语句处于**同一个事务**中——触发体报错会令原写入一并失败，原事务回滚时流水也会一起撤销。
3. **`UPDATE OF "col"` 只看列是否出现在 `SET`**：哪怕新值等于旧值也会触发；若要求“值真变了才记日志”，需加 `WHEN OLD."col" IS NOT NEW."col"`。
4. **视图不可直接写**：普通表用 `BEFORE` / `AFTER`；对视图拦截写入需用后续视图章节的 `INSTEAD OF` 触发器。

---

## 7. 软删除（Soft Delete）

物理删除（`DELETE`）直接抹掉表记录；**软删除**给表加一个标记列，用 `UPDATE` 把记录标为“已删除”，日常查询统一过滤掉标记行：

```sql
-- 1. 增加软删除标记列，默认 0 表示正常未删
ALTER TABLE "collections"
ADD COLUMN "deleted" INTEGER NOT NULL DEFAULT 0 CHECK ("deleted" IN (0, 1));

-- 2. 软删除：本质是 UPDATE，物理行仍在表里
UPDATE "collections"
SET "deleted" = 1
WHERE "title" = 'Farmers working at dawn';

-- 3. 日常读取：所有查询入口都必须带上过滤条件
SELECT "id", "title"
FROM "collections"
WHERE "deleted" = 0;
```

### 软删除带来的连锁影响与边界

- **唯一约束仍被占用**：物理行没删，原行的 `accession_number` 仍在 `UNIQUE` 索引里，重新插入同号会报冲突。
- **不触发 `DELETE` 触发器**：执行的是 `UPDATE`，上面监听 `BEFORE DELETE` 的 `"sell"` 触发器不会运行。
- **`deleted = 0` vs `deleted != 1`**：若列未严格加 `NOT NULL CHECK ("deleted" IN (0, 1))`，两者在异常值下行为不同（`NULL` 在两边都会被丢弃，而意外写入 `2` 会被 `deleted != 1` 误当成未删保留）——写 `WHERE "deleted" = 0` 并配齐列约束最稳妥。
- **合规红线**：当法规（如 GDPR“被遗忘权”）要求彻底清除个人数据时，软删除不能替代物理删除。

---

## 8. 写入语句速览与安全习惯

| 语句 | 语法骨架 | 动手前必核对 |
|---|---|---|
| `INSERT` | `INSERT INTO "表" (列...) VALUES (...);` | 列清单与值顺序一致；是否触发 `UNIQUE` / `NOT NULL` |
| `INSERT ... SELECT` | `INSERT INTO "目标表" (列...) SELECT ... FROM "中转表";` | CSV 空串 `''` 是否需转 `NULL` |
| `UPDATE` | `UPDATE "表" SET "列" = 值 WHERE 条件;` | 先用同一 `WHERE` 跑 `SELECT` 预览命中行 |
| `DELETE` | `DELETE FROM "表" WHERE 条件;` | 是否开启 `PRAGMA foreign_keys = ON`；确认 `ON DELETE` 波及范围 |
| `CREATE TRIGGER` | `CREATE TRIGGER "名" BEFORE/AFTER 事件 ON "表" BEGIN ... END;` | 分清 `OLD` / `NEW` 及逐行触发次数 |

---

## 方法选择速查

### 读题四问

```text
动作本质是什么？      → 新增（INSERT）、改值（UPDATE）、真删（DELETE）、还是隐藏（软删除）
怎样精准锁定目标行？  → 主键最稳；按名称子查询前先确认是否会重名返回多行
外键与约束怎么反应？  → 删父行看子表 ON DELETE；导入空串先核对 NULL 与类型
需不需要自动留痕？    → 表上每次增删改都自动写流水用 TRIGGER
```

### 主结构选择

```text
A. 单条或少量新增            → INSERT INTO ... (列清单) VALUES (...), (...)
B. 导入缺自增主键的 CSV      → .import 入 temp 表 → INSERT INTO ... SELECT → 洗空串 → 删 temp
C. 按关联表条件改字段        → UPDATE ... SET ... WHERE col =/IN (SELECT ...)
D. 永久移除且清理子表关联    → 先删子表关联行，或子表外键配 ON DELETE CASCADE
E. 隐藏记录但保留历史可恢复  → 加 deleted 标记列 + UPDATE 置 1 + 查询筛 deleted = 0
F. 表增删改时自动写审计表    → CREATE TRIGGER ... BEFORE/AFTER ... BEGIN ... END
```

### 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| 代理主键 `id` vs 业务唯一号 | 自动生成 `id` 不防业务重复，业务号仍须 `NOT NULL UNIQUE` |
| 普通整数主键 vs `AUTOINCREMENT` | 后者防止自动复用已删历史行号，但不保证连续无跳号 |
| 多行 `INSERT` 报错 vs 显式事务 | 单条多行 `INSERT` 失败只撤回本语句，不撤回前面已成功的独立语句 |
| CSV 空单元格 vs `NULL` | `.import` 默认把空单元格导成 `''`，需 `UPDATE` 显式转为 `NULL` |
| `NO ACTION` vs 未开外键 | 开启 `PRAGMA foreign_keys = ON` 后，`NO ACTION` 遇子行引用同样报错拒绝 |
| `ON DELETE CASCADE` 的波及面 | 删画家只级联删 `created` 关联行，不会删另一端 `collections` 里的画作 |
| `DELETE` vs 软删除 | 软删除实质是 `UPDATE`，仍占 `UNIQUE` 名额且不触发 `DELETE` 触发器 |
| `OLD` vs `NEW` | `INSERT` 只有 `NEW`；`DELETE` 只有 `OLD`；`UPDATE` 两者皆有 |

### 决策样例

**样例 1：把不含 `id` 列的馆藏 CSV 导入带自增主键与可空日期的 `collections` 表**

- 先 `.import --csv mfa.csv temp` 生成临时表，再 `INSERT INTO "collections" ("title", "accession_number", "acquired") SELECT ... FROM "temp";`。
- 紧接着执行 `UPDATE "collections" SET "acquired" = NULL WHERE "acquired" = '';` 把空串还原为 `NULL`，核对行数后 `DROP TABLE "temp";`。

**样例 2：删除一位艺术家，要求自动清理其署名关系但保留画作本身**

- 在子表 `created` 的外键定义上声明 `FOREIGN KEY ("artist_id") REFERENCES "artists"("id") ON DELETE CASCADE`。
- 连接开启 `PRAGMA foreign_keys = ON;` 后，先 `SELECT` 核对目标画家，再执行 `DELETE FROM "artists" WHERE ...;`——`created` 中对应行自动级联清除，`collections` 中的画作完好保留。

---

## 来源

- [CS50 SQL · Week 3 官方视频](https://cs50.harvard.edu/sql/weeks/3/)
- [CS50 SQL · Week 3 官方笔记](https://cs50.harvard.edu/sql/notes/3/)
- [本地课堂源码](../lecture-source/README.md) · [图片来源说明](images/README.md)
- [SQLite · INSERT](https://www.sqlite.org/lang_insert.html) · [AUTOINCREMENT](https://www.sqlite.org/autoinc.html) · [Foreign Key Actions](https://www.sqlite.org/foreignkeys.html#fk_actions) · [CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html) · [CLI 与 CSV 导入](https://www.sqlite.org/cli.html#csv_import)

课程材料来自 CS50 / Harvard University，按 [课程许可](https://cs50.harvard.edu/sql/license/) 采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文为中文复习笔记，非官方笔记 1:1 翻译。
