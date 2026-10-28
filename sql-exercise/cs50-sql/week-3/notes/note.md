# Week 3 · Writing（写入与维护）复习讲义

这份讲义用于看完 Week 3 视频后的复盘。主线是：根据新增、修改、移除、隐藏和自动记录五类需求，选择 `INSERT`、`UPDATE`、`DELETE`、软删除或触发器，并在写入前确认目标行和约束。

## 课堂主线

### 1. 插入与自动编号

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

显式列清单可以与表定义顺序不同；省略列清单时才必须按表定义顺序提供所有值。

省略 SQLite 整数主键时，通常自动生成新编号。普通整数主键按当前最大编号生成，删除最高编号后可能复用；`AUTOINCREMENT` 防止复用已提交的历史编号，但不填补空号，也不保证连续。业务编号是否允许复用，应在设计时决定。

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

一条多行 `INSERT` 是一个语句级单元；某行违反约束时，本条语句不会部分成功插入。它与“多个语句组成的事务”不是同一概念。

### 3. CSV 导入与查询转存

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

### 4. 删除与外键动作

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

常见 `ON DELETE` 动作：

| 动作 | 父行仍被引用时 |
|---|---|
| `NO ACTION` | 默认；不清理子行，仍须通过外键检查，通常拒绝删除 |
| `RESTRICT` | 有依赖时立即拒绝 |
| `SET NULL` | 子行保留，引用列置 `NULL` |
| `SET DEFAULT` | 引用列置默认值；默认值也必须满足外键 |
| `CASCADE` | 自动删除引用该父行的子行 |

`NO ACTION` 不表示关闭约束或允许悬空引用。级联删除只沿声明的关系传播，不会自动删除业务上相关的所有表。

<a href="images/artist-collection-links.jpg"><img src="images/artist-collection-links.jpg" alt="created 表通过 artist_id 和 collection_id 连接艺术家与藏品" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 5. 更新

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

`SET` 的子查询找新作者编号；`WHERE` 的子查询定位目标作品。不要因为只改一列而省略 `WHERE`。课堂源码中的漏 `WHERE` 示例会把全部归属改成同一作者，应在临时库观察。

数据清洗同样是更新。例如先统一去空格和大写，再修正拼写错误；清洗规则应保留业务判断，不能只凭字符串相似度自动改数据。

### 6. 触发器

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
- `DEFAULT 0` 不等于 `NOT NULL`，显式写入 `NULL` 仍可能合法。

若隐私或合规要求真正删除数据，软删除不能替代物理删除。写入演示必须使用临时库或数据库副本；源码状态和运行方式见[课堂源码说明](../lecture-source/README.md)。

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
