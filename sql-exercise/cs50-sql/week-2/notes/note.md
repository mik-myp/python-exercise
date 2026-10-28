# Week 2 · Designing（设计）

## 本周问题与成果

本周从“查询已有表”转向设计表、选择类型、定义约束和修改结构。Schema 描述有哪些表、列及规则；设计从每行含义开始，而不是先背语法。

复习后应能：

1. 把重复保存乘客、车站、刷卡等事实的单表规范化为合适的表。
2. 区分 SQLite storage class 与 type affinity。
3. 用主键、外键、复合主键和列约束表达业务规则。
4. 用 `ALTER TABLE` 理解已有结构的变化，同时不把它误当成无损迁移方案。

<a href="images/initial-subway-table.jpg"><img src="images/initial-subway-table.jpg" alt="同一乘客姓名和车站名称随多次地铁进出记录重复保存" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

一次访问占一行没有问题，但反复保存乘客、车站资料，会增加修改不一致的机会。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 结构演进 | 源码 | 变化 |
|---|---|---|
| 无类型三表 | [schema0.sql](../lecture-source/schema/schema0.sql) | `riders`、`stations`、`visits` |
| 补类型 | [schema1.sql](../lecture-source/schema/schema1.sql) | `INTEGER` / `TEXT` |
| 补身份和引用 | [schema2.sql](../lecture-source/schema/schema2.sql) | 主键、外键 |
| 补列规则 | [schema3.sql](../lecture-source/schema/schema3.sql) | `NOT NULL`、`UNIQUE` |
| 改业务粒度 | [schema4.sql](../lecture-source/schema/schema4.sql) | `riders` / `visits` 改为 `cards` / `swipes` |
| 强制必填 | [schema5.sql](../lecture-source/schema/schema5.sql) | 刷卡关键字段 `NOT NULL` |
| 默认时间 | [schema6.sql](../lecture-source/schema/schema6.sql) | `DEFAULT CURRENT_TIMESTAMP` |
| 取值规则 | [schema7.sql](../lecture-source/schema/schema7.sql) | `ENUM` 型取值、金额不能为 0 |

`schema0.sql`～`schema7.sql` 是 8 个完整快照，不是可在同一库中累加执行的迁移。每个版本都应在空库或明确清理后观察。`ALTER TABLE` 链另用早期版本库执行：[alter0.sql](../lecture-source/alter/alter0.sql)～[alter3.sql](../lecture-source/alter/alter3.sql)。

## 课堂检查点

| 检查点 | 观察 |
|---|---|
| 从单表到三表 | `riders`、`stations`、`visits` 的一行分别代表什么 |
| 无类型到有类型 | 编号、姓名、线路的预期形态进入 schema |
| 身份与引用 | 主键标识本表记录，外键指向另一表 |
| 组合唯一 | 复合主键限制组合，不是每列分别唯一 |
| 业务粒度变化 | 乘客访问改成交通卡的一次刷卡事件 |
| 列级规则 | 必填、唯一、默认值、取值检查 |
| 已有结构变化 | 改表名、加列、改列名、删列 |

## 核心概念

### 规范化与关系

**规范化**（normalizing）将事实放到合适的表中，减少冗余。课堂先拆成：

- `riders`：一位乘客。
- `stations`：一个车站。
- `visits`：某乘客的一次到站访问。

主要字段：

| 表 | 字段 | 含义 |
|---|---|---|
| `riders` | `id`, `name` | 乘客编号、姓名 |
| `stations` | `id`, `name`, `line` | 车站编号、站名、线路 |
| `visits` | `rider_id`, `station_id` | 本次访问的乘客和车站编号 |

一位乘客可访问多个车站，一个车站也可被多个乘客访问，因此是多对多关系。`visits` 或后续 `swipes` 表承担关系 / 事件事实。

### `CREATE TABLE`

**`CREATE TABLE`** 后写表名，括号内定义列，列之间用逗号分隔：

```sql
CREATE TABLE "riders" (
    "id",
    "name"
);
```

最初可以不声明类型，但这只能说明列名，还不能说明能放什么值。用 SQLite 点命令查看结构：

```text
.schema riders
```

建表语句可保存在 `.sql` 文件中；修改文件不会自动改变已经建好的表。

### Storage class 与 type affinity

SQLite 有五个 storage class：

| Storage class | 可保存的值 |
|---|---|
| `NULL` | 缺失值 |
| `INTEGER` | 整数 |
| `REAL` | 浮点数 |
| `TEXT` | 文本 |
| `BLOB` | 二进制字节 |

`NULL`、空字符串 `''` 和数值 `0` 含义不同，不能互相替代。

普通表有五种 type affinity：

| 亲和性 | 常见行为 |
|---|---|
| `TEXT` | 数字通常转成文本 |
| `INTEGER` | 可转换的数字文本尝试转成整数 |
| `REAL` | 数值倾向以浮点形式表示 |
| `NUMERIC` | 可转换文本尝试转成整数或浮点数 |
| `BLOB` | 不主动按文本或数值规则转换 |

类型亲和性是列倾向采用的转换方式，不是严格输入限制：

```text
INTEGER 列 + 文本 '25'      → 通常保存整数 25
INTEGER 列 + 文本 'hello'   → 无法转换时保留文本
TEXT 列    + 整数 25        → 通常保存文本 '25'
```

不声明类型的列是 `BLOB` affinity，不等于默认 `NUMERIC`。SQLite 也没有单独的 `BOOLEAN` 类型；常见做法是用 `0` / `1`，必要时配合 `CHECK`。

### 主键、外键与复合规则

类型说明值的形态，约束才规定什么数据可以进入表：

```sql
CREATE TABLE "riders" (
    "id" INTEGER,
    "name" TEXT,
    PRIMARY KEY ("id")
);

CREATE TABLE "stations" (
    "id" INTEGER,
    "name" TEXT,
    "line" TEXT,
    PRIMARY KEY ("id")
);

CREATE TABLE "visits" (
    "rider_id" INTEGER,
    "station_id" INTEGER,
    FOREIGN KEY ("rider_id") REFERENCES "riders" ("id"),
    FOREIGN KEY ("station_id") REFERENCES "stations" ("id")
);
```

<a href="images/riders-visits-stations.svg"><img src="images/riders-visits-stations.svg" alt="访问记录中的乘客编号和车站编号分别引用对象表，同一乘客可以多次访问同一站" width="640" height="360" style="max-width:100%;height:auto;object-fit:contain;"></a>

上图用箭头说明外键引用方向。若要核对官方 ER 图中的类型和关系线，可点开下图放大阅读：

<a href="images/riders-stations-types.jpg"><img src="images/riders-stations-types.jpg" alt="官方 ER 图：乘客、访问和车站三张表带有字段类型和关系线" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

外键检查启用时，非空编号必须找到被引用记录。外键不自动保证必填，也不会替查询自动连接。

复合主键限制整个组合唯一：

```sql
CREATE TABLE "visits" (
    "rider_id" INTEGER,
    "station_id" INTEGER,
    PRIMARY KEY ("rider_id", "station_id")
);
```

| 要记录的事实 | 这个复合主键是否合适 |
|---|---|
| 某乘客是否访问过某站 | 合适 |
| 某乘客每一次到站访问 | 不合适，需要允许同一组合重复 |

SQLite 中非整数单列主键、复合主键列仍可能允许 `NULL`；需要必填时应显式加 `NOT NULL`。

### 列约束与刷卡事件

常见列约束：

| 写法 | 作用 | 边界 |
|---|---|---|
| `NOT NULL` | 值不能缺失 | 不拒绝空字符串 |
| `UNIQUE` | 非空值不能重复 | SQLite 允许多个 `NULL` |
| `DEFAULT 值` | 未提供该列时使用默认值 | 显式提供 `NULL` 不触发默认值 |
| `CHECK (条件)` | 限定范围或允许值 | 条件结果为 `NULL` 仍可能通过 |

当业务改为记录“哪张交通卡在何时、何站，做了什么操作，金额是多少”，一行不能再只是“乘客到过车站”：

<a href="images/cards-swipes-stations.svg"><img src="images/cards-swipes-stations.svg" alt="每次刷卡事件都有独立编号，并关联交通卡和车站，记录动作、时间和金额" width="640" height="360" style="max-width:100%;height:auto;object-fit:contain;"></a>

需要核对官方原图的实体和关系线时，可对照下图；完整约束仍以下方建表语句为准：

<a href="images/cards-swipes-relations.jpg"><img src="images/cards-swipes-relations.jpg" alt="官方 ER 图：交通卡、刷卡事件和车站三张实体之间的关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

最终快照省略开头的删表语句：

```sql
CREATE TABLE "cards" (
    "id" INTEGER,
    PRIMARY KEY ("id")
);

CREATE TABLE "stations" (
    "id" INTEGER,
    "name" TEXT NOT NULL UNIQUE,
    "line" TEXT NOT NULL,
    PRIMARY KEY ("id")
);

CREATE TABLE "swipes" (
    "id" INTEGER,
    "card_id" INTEGER,
    "station_id" INTEGER,
    "type" TEXT NOT NULL CHECK ("type" IN ('enter', 'exit', 'deposit')),
    "datetime" NUMERIC NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "amount" NUMERIC NOT NULL CHECK ("amount" != 0),
    PRIMARY KEY ("id"),
    FOREIGN KEY ("station_id") REFERENCES "stations" ("id"),
    FOREIGN KEY ("card_id") REFERENCES "cards" ("id")
);
```

每次刷卡有自己的 `id`，所以同一张卡在同一站可以多次产生事件。`NUMERIC` 不保证金额是精确十进制数，也不保证输入一定是数值；金额迁移到其他 DBMS 时要使用对应精确类型。

### `ALTER TABLE`

课堂源码演示：

```sql
ALTER TABLE "visits" RENAME TO "swipes";
ALTER TABLE "swipes" ADD COLUMN "ttpe" TEXT;
ALTER TABLE "swipes" RENAME COLUMN "ttpe" TO "type";
ALTER TABLE "swipes" DROP COLUMN "type";
```

`ttpe` 是课堂故意写错的列名。每个操作改变已有表结构；`DROP TABLE` 删除整张表及其数据，与 `DROP COLUMN` 不同。

修改结构时还要考虑已有数据：

- 新增 `NOT NULL` 列通常需要兼容旧记录的非空默认值。
- 删除列可能被主键、唯一约束或其他定义依赖阻止。
- 复杂迁移应按 SQLite 版本查阅官方文档，不能把本周语法当成永久功能上限。

## 预期错误与运行提醒

- `schema0`～`schema7` 每份开头都有删表语句，是独立演示版本，不是保留旧数据的迁移。
- 在同一个库中连续读取多个 schema 会遇到同名表冲突或误删数据。
- `ALTER` 链应使用早期无外键版本；官方笔记的 `DROP COLUMN` 没有对应独立源码文件，可用临时表补齐语法观察。
- 外键约束在 SQLite 连接中需要显式启用；本周重点是设计，不展开外键动作。
- `PRIMARY KEY` 名称本身不足以推断所有 SQLite 主键列必填。
- `CHECK(NULL)` 可能通过，必要时应先加 `NOT NULL`。

## 跨周连接

- Week 1 读懂关系，Week 2 把关系写成 schema 和约束。
- Week 3 将向这些结构中插入、更新、删除数据，并处理外键动作。
- Week 6 会把同一 MBTA 业务迁移到 MySQL / PostgreSQL，类型和枚举语义不能只靠替换引号。

## 复习自测

### 闭卷问题

1. 为什么单表反复保存乘客、车站和余额会增加不一致机会？
2. `riders`、`stations`、`visits` 各自的一行分别代表什么？
3. storage class 和 type affinity 有什么区别？
4. 不声明类型的列是什么 affinity？为什么它不等于严格类型检查？
5. `PRIMARY KEY`、`FOREIGN KEY` 分别解决什么问题？
6. `PRIMARY KEY ("rider_id", "station_id")` 限制每一列还是整个组合？
7. 为什么多次刷卡事件不能只用卡编号和车站编号做主键？
8. `NOT NULL`、`UNIQUE`、`DEFAULT`、`CHECK` 分别检查什么？
9. 为什么显式插入 `NULL` 不会触发 `DEFAULT`？
10. `CHECK` 条件结果为 `NULL` 时为什么可能通过？
11. `RENAME`、`ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN` 分别改变什么？
12. 为什么不能把 `schema0`～`schema7` 当作同一数据库中的连续迁移？
13. SQLite 中常用什么方式表示 Boolean？迁移时要注意什么？

### 运行观察题

1. 分别在空库读取 `schema2.sql` 和 `schema4.sql`，用 `.schema` 对比 `visits` 与 `swipes` 的粒度。
2. 建临时 `INTEGER` / `TEXT` 列，插入 `'25'`、`25`、`'hello'`，用 `typeof()` 观察实际存储。
3. 构造 `UNIQUE` 列的两个 `NULL`，说明结果与 `NOT NULL` 的差别。

## 官方资料与许可

本文依据 CS50 / Harvard University 官方课程进行中文整理，复用课堂 SQL 与插图；SQLite 文档用于核对具体行为。本文保留结构演进和课堂源码路径，压缩重复中间版本和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地图片：[图片选择、重绘、官方原图与来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。
- 署名与许可：课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL · Week 2 官方视频](https://cs50.harvard.edu/sql/weeks/2/)
- [CS50 SQL · Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)
- [SQLite · Datatypes 与 Type Affinity](https://www.sqlite.org/datatype3.html)
- [SQLite · CREATE TABLE、键与列约束](https://www.sqlite.org/lang_createtable.html)
- [SQLite · Foreign Key Support](https://www.sqlite.org/foreignkeys.html)
- [SQLite · ALTER TABLE](https://www.sqlite.org/lang_altertable.html)
