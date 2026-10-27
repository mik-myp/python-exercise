# Week 2 · Designing（设计）

## 从每行含义确定表的结构

本周从“查询已有表”转向**设计表、选择类型、定义约束和修改结构**。Schema（数据库结构）描述有哪些表、列及规则；设计从每行含义开始，而不是先列语法。

课堂先把乘客和车站信息放在同一张表：

<a href="images/initial-subway-table.jpg"><img src="images/initial-subway-table.jpg" alt="同一乘客姓名和车站名称随多次地铁进出记录重复保存" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

图中的三个记录字段：

| 字段 | 含义 |
|---|---|
| `action` | 动作 |
| `fare` | 费用 |
| `balance` | 余额 |

一次访问占一行没有问题，但反复保存乘客、车站资料，会增加修改不一致的机会。

**规范化**（normalizing）将事实放到合适的表中，减少冗余。课程先拆成三张表，每行分别表示：

- `riders`：一位乘客。
- `stations`：一个车站。
- `visits`：某乘客的一次到站访问。

对应的主要字段：

| 表 | 字段 | 含义 |
|---|---|---|
| `riders` | `id` | 乘客编号 |
| `riders` | `name` | 乘客姓名 |
| `stations` | `id` | 车站编号 |
| `stations` | `name` | 站名 |
| `stations` | `line` | 线路 |
| `visits` | `rider_id` | 本次访问的乘客编号 |
| `visits` | `station_id` | 本次访问的车站编号 |

这些表的对应关系沿用 Week 1 的关联思路；本周重点是把结构写出来。

> **操作提醒：** 下面的不同建表版本**分别在空库观察**，不要连续创建同名表。

## 课堂演示路线

官方课堂先把地铁信息拆成 `riders`、`stations`、`visits` 三张表，再逐步补类型、键和约束；后半段把“乘客”改成“交通卡”，把“访问”改成一次 `swipes` 事件。源码中的 8 个 schema 是 8 个完整快照，不是可在同一库中累加执行的迁移：

| 课堂阶段 | 源码 | 结构变化 |
|---|---|---|
| 先有表和列 | [schema0.sql](../lecture-source/schema/schema0.sql) | 乘客、车站、访问记录暂无类型 |
| 补类型亲和性 | [schema1.sql](../lecture-source/schema/schema1.sql) | 给列声明 `INTEGER` / `TEXT` |
| 补身份和引用 | [schema2.sql](../lecture-source/schema/schema2.sql) | 加主键与外键 |
| 补列规则 | [schema3.sql](../lecture-source/schema/schema3.sql) | 加 `NOT NULL`、`UNIQUE` |
| 改业务粒度 | [schema4.sql](../lecture-source/schema/schema4.sql) | `riders` / `visits` 改为 `cards` / `swipes`，刷卡事件有独立 `id` |
| 先强制必填 | [schema5.sql](../lecture-source/schema/schema5.sql) | 刷卡类型、时间、金额加 `NOT NULL` |
| 加默认时间 | [schema6.sql](../lecture-source/schema/schema6.sql) | `datetime` 加 `DEFAULT CURRENT_TIMESTAMP` |
| 加取值规则 | [schema7.sql](../lecture-source/schema/schema7.sql) | `type` 限定枚举，金额不能为 `0` |

`ALTER TABLE` 用另一条早期版本链观察：[alter0.sql](../lecture-source/alter/alter0.sql) 删表，[alter1.sql](../lecture-source/alter/alter1.sql) 改表名，[alter2.sql](../lecture-source/alter/alter2.sql) 新增故意拼错的 `ttpe` 列，[alter3.sql](../lecture-source/alter/alter3.sql) 改列名。官方笔记还演示了 `DROP COLUMN`，本地源码包没有单独文件；两者不要混在同一个“可累加迁移”理解里。

### 源码阅读约定

阅读 `schema0`～`schema7` 时，把每个文件都当作课程某一时刻的完整结构快照：先在空库读取当前版本，执行 `.schema`，再对比下一版。不要把版本号理解成自动升级脚本。`ALTER` 链另用一个早期版本库观察；其中拼写错误的 `ttpe` 是刻意演示，官方笔记的 `DROP COLUMN` 不在这条源码链里。本周所有演示只建结构，没有插入数据，查询结果为空是正常现象。

源码：[课堂资料与各建表版本](../lecture-source/README.md)。

## CREATE TABLE：创建表

源码：[schema0.sql](../lecture-source/schema/schema0.sql)。课堂先用 `CREATE TABLE` 把规范化后的三张表写成最简结构，暂时不声明类型。

**`CREATE TABLE`** 后写表名，括号内定义列，列之间用逗号分隔，语句末尾加分号。最初可以不声明类型：

```sql
CREATE TABLE "riders" (
    "id",
    "name"
);
```

此时只创建结构，没有乘客数据。用 SQLite 点命令查看定义：

```text
.schema riders
```

`.schema` 查看全部表的定义。点命令不加分号。

建表语句可保存在 `.sql` 文件中，但**修改文件不会自动改变已经建好的表**。


## Data Types and Storage Classes：值怎样存储

课堂从 [schema0.sql](../lecture-source/schema/schema0.sql) 的无类型列走到 [schema1.sql](../lecture-source/schema/schema1.sql) 的声明类型。看到 schema 有列名却还不能解释“能放什么值”后，课程转入 SQLite 的存储类别和类型亲和性：前者描述值实际怎样保存，后者描述列倾向于怎样转换输入。

SQLite 的**存储类别**描述一个值实际如何保存：

| 存储类别 | 含义 | 示例 |
|---|---|---|
| `NULL` | 未知或缺失 | `NULL` |
| `INTEGER` | 整数 | `25` |
| `REAL` | 浮点数 | `2.4` |
| `TEXT` | 文本 | `'Harvard'` |
| `BLOB` | 二进制数据 | 图片、音频的字节 |

`NULL`、空字符串 `''` 和数值 `0` 含义不同，不能互相替代。

### Type Affinities：列倾向如何转换输入

**类型亲和性**是列倾向采用的转换方式，不是严格的输入限制。SQLite 普通表有五种亲和性：

| 亲和性 | 常见行为 |
|---|---|
| `TEXT` | 数字通常转成文本 |
| `INTEGER` | 可转换的数字文本尝试转成数值 |
| `REAL` | 数值倾向以浮点形式表示 |
| `NUMERIC` | 可转换的数字文本尝试转成整数或浮点数 |
| `BLOB` | 不主动按文本或数值规则转换 |

SQLite 没有单独的 `BOOLEAN` 类型；常见做法是用整数 `0` 和 `1` 表示假/真，或用 `CHECK` 限制可选值。迁移到其他 DBMS 时再核对是否有原生 Boolean 类型。

以下是普通表的**输入与存储结果示意**，不是新的操作语法：

| 列的声明 | 输入值 | 实际保存为 |
|---|---|---|
| `INTEGER` | 文本 `'25'` | 整数 `25` |
| `INTEGER` | 文本 `'hello'` | 文本 `'hello'` |
| `TEXT` | 整数 `25` | 文本 `'25'` |
| 不声明类型 | 文本 `'25'` | 文本 `'25'` |

> **注意：声明 `INTEGER` 不等于拒绝所有非整数输入。** 不声明类型时是 `BLOB` 亲和性，也不意味着输入都会变成二进制。官方笔记问答处容易读成默认 `NUMERIC`；按 SQLite 官方文档，未声明类型的列具有 `BLOB` 亲和性。

## Adding Types：把类型落实到列

源码：[schema1.sql](../lecture-source/schema/schema1.sql)。课堂把上一节的存储类别落实到车站和乘客等列上，于是 schema 开始表达编号、姓名和线路的预期形态。

在列名后声明类型，例如车站表：

```sql
CREATE TABLE "stations" (
    "id" INTEGER,
    "name" TEXT,
    "line" TEXT
);
```

编号用整数，站名和线路用文本。

课程每站只保存一个 `line` 值；若需求是一站可属于多条线路，就需要重新设计线路及关联关系，不能只靠给这一列换类型解决。


## Table Constraints：身份、引用与组合规则

源码：[schema2.sql](../lecture-source/schema/schema2.sql)。类型只说明值的形态，还不能保证“这行是谁”和“外键指向哪里”。课堂接着加表级约束，用主键标识本表记录，用外键建立引用。

**约束**规定什么数据可以进入表。表级约束写在列定义之后，适合表达主键、外键及多列共同遵守的规则。

### PRIMARY KEY：标识本表记录

源码：[schema2.sql](../lecture-source/schema/schema2.sql)。**主键**（`PRIMARY KEY`）用于唯一标识一行；**外键**（`FOREIGN KEY`）通过引用另一个表的键，表达记录之间的联系：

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

| 声明 | 指向哪里 |
|---|---|
| `PRIMARY KEY ("id")` | 本表的 `id` |
| `REFERENCES "riders" ("id")` | 被引用的 `riders` 表及其 `id` 列 |

一张表只能声明一个主键，但主键可以包含多列。单列主键也可紧接列定义书写，例如 `"id" INTEGER PRIMARY KEY`。


### FOREIGN KEY：检查引用，不限制访问次数

<a href="images/riders-visits-stations.svg"><img src="images/riders-visits-stations.svg" alt="访问记录中的乘客编号和车站编号分别引用对象表，同一乘客可以多次访问同一站" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

箭头表示外键的引用方向，`N` 表示可有多条访问记录。上方两个外键允许重复，否则一个乘客或车站只能出现在一次访问中。

外键检查启用时，非空编号必须找到被引用记录。

**外键不自动保证必填，也不会替查询自动完成连接。** 本地开启检查的操作见[课堂源码说明](../lecture-source/README.md#阅读时需要区分的规则)。

### 复合主键：组合唯一是否符合需求

这个对照用于读 [schema2.sql](../lecture-source/schema/schema2.sql) 中 `visits` 的粒度；后续 [schema4.sql](../lecture-source/schema/schema4.sql) 改为每次刷卡事件独立 `id`。

如果给 `visits` 加上 `PRIMARY KEY ("rider_id", "station_id")`，限制的是**整个组合不能重复**，不是每一列分别唯一：

| 乘客编号 | 车站编号 | 对复合主键的影响 |
|---|---|---|
| 1 | 2 | 第一次记录此组合，可以保存 |
| 1 | 3 | 组合不同，可以保存 |
| 1 | 2 | 再次记录同一组合，会被拒绝 |

| 要记录的事实 | 这个复合主键是否合适 |
|---|---|
| 某乘客是否访问过某站 | 合适，每个组合只需一行 |
| 某乘客每一次到站访问 | 不合适，需要允许同一组合多次出现，可给事件独立编号 |

SQLite 普通表中，单列非整数主键和复合主键列都可能允许 `NULL`。

需要这些列必填时，应显式声明 `NOT NULL`，不能只依赖主键名称推断非空规则。

## Column Constraints：限定列的值

源码：[schema3.sql](../lecture-source/schema/schema3.sql)。表级约束解决身份和引用后，课堂继续收紧单个字段的规则：车站名和线路不能缺失，站名不能重复。

列级规则紧接在类型后。先要求车站名称、线路必填，并且站名唯一：

```sql
CREATE TABLE "stations" (
    "id" INTEGER,
    "name" TEXT NOT NULL UNIQUE,
    "line" TEXT NOT NULL,
    PRIMARY KEY ("id")
);
```

站名唯一是这个案例的选择，不是所有车站系统的通用要求。


| 写法 | 作用 | 当前要记住的边界 |
|---|---|---|
| `NOT NULL` | 值不能缺失 | 不会拒绝空字符串 `''` |
| `UNIQUE` | 非空值不能重复 | SQLite 允许多个 `NULL`，必填需配合 `NOT NULL` |
| `DEFAULT 默认值` | 未提供该列时使用默认值 | 显式提供 `NULL` 不会换成默认值 |
| `CHECK (条件)` | 限定范围或允许值 | 条件结果为 `NULL` 仍可通过，必填需另加 `NOT NULL` |

表级和列级是书写位置的区别，并非互不重叠的功能清单。例如 `UNIQUE ("name", "line")` 表示站名、线路**组合唯一**，与两列各自写 `UNIQUE` 不同。

### 在刷卡模型中使用 DEFAULT 与 CHECK

源码：[schema4.sql](../lecture-source/schema/schema4.sql)～[schema7.sql](../lecture-source/schema/schema7.sql)。课堂发现 `visits` 的粒度是“某乘客到某站”，不能表达一张卡在同一站的多次进出和充值；于是把对象改成交通卡，把一行改成一次刷卡事件，再逐步加必填、默认值和取值规则。

需求改为记录“哪张交通卡在何时、何站，做了什么操作，金额是多少”。课程将 `riders` 换成 `cards`，让每次 `swipes` 刷卡事件有自己的编号：

<a href="images/cards-swipes-stations.svg"><img src="images/cards-swipes-stations.svg" alt="每次刷卡事件都有独立编号，并关联交通卡和车站，记录动作、时间和金额" width="640" height="360" style="max-width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: contain;"></a>

同一张卡在同一站可以产生多次事件，因此不能只用卡、站两个编号作为事件的主键。课堂随后分四步收紧结构：[schema4.sql](../lecture-source/schema/schema4.sql) 把对象改成交通卡和刷卡事件，[schema5.sql](../lecture-source/schema/schema5.sql) 先要求关键信息非空，[schema6.sql](../lecture-source/schema/schema6.sql) 给时间默认值，[schema7.sql](../lecture-source/schema/schema7.sql) 再限定类型和金额。下面是最终快照，省略开头的删表语句：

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

| 字段 | 从声明读出的规则 |
|---|---|
| `type` | `IN` 限定为 `enter`（进站）、`exit`（出站）、`deposit`（充值），且不可缺失 |
| `datetime` | 不可缺失；省略时用 `CURRENT_TIMESTAMP`，即当前 UTC 时间，形式为 `YYYY-MM-DD HH:MM:SS` |
| `amount` | 不可缺失，且不能为数值 `0` |
| `card_id` | 引用交通卡，但没有 `NOT NULL`，仍允许缺失 |
| `station_id` | 引用车站，但没有 `NOT NULL`，仍允许缺失 |

`NUMERIC` 不保证金额是精确十进制数，也不保证输入一定是数值；时间戳在这里实际按文本保存。

如果业务要求每次刷卡都必须关联卡和车站，就要给两列再加 `NOT NULL`。**建表成功不代表需求中的所有规则已经表达完整。**

## ALTER TABLE：修改已有结构

源码：[alter0.sql](../lecture-source/alter/alter0.sql)～[alter3.sql](../lecture-source/alter/alter3.sql)。schema 文件展示的是“重建后的快照”；课堂还用 `ALTER TABLE` 演示如何在已有表上改名、加列和改列名。

**`ALTER TABLE`** 修改已有表的结构。课堂源码把几个操作拆开演示：

| 操作 | 源码 | 效果 |
|---|---|---|
| 删除表 | [alter0.sql](../lecture-source/alter/alter0.sql) | 删除整张表及其数据 |
| 重命名表 | [alter1.sql](../lecture-source/alter/alter1.sql) | 保留数据，把 `visits` 改名为 `swipes` |
| 添加列 | [alter2.sql](../lecture-source/alter/alter2.sql) | 新增故意拼错的 `ttpe` 字段 |
| 重命名列 | [alter3.sql](../lecture-source/alter/alter3.sql) | 把 `ttpe` 改为 `type` |

官方笔记还演示了 `DROP COLUMN`，但本地源码包没有对应的单独文件；下面用同一条 SQL 链补齐这个语法对照。

在另一个空库中，用课堂早期的无外键版本观察：

```sql
CREATE TABLE "visits" (
    "rider_id" INTEGER,
    "station_id" INTEGER
);

ALTER TABLE "visits" RENAME TO "swipes";
ALTER TABLE "swipes" ADD COLUMN "ttpe" TEXT;
ALTER TABLE "swipes" RENAME COLUMN "ttpe" TO "type";
ALTER TABLE "swipes" DROP COLUMN "type";
```

`ttpe` 是课堂故意写错的列名。

每步用 `.schema swipes` 看变化。改名不会自动增加刷卡业务所需的其他字段和约束。

前三种操作分别对应上表的 `alter1`～`alter3`；删列见官方笔记。

修改结构时，已有数据和约束会影响操作：

- **新增列**：要兼容已有记录；已有数据时新增 `NOT NULL` 列，通常需要合适的非空默认值。
- **删除列**：如果该列被主键、唯一约束或其他定义依赖，删除可能被阻止。

更复杂的改动按实际连接版本查[官方文档](https://www.sqlite.org/lang_altertable.html)，不把本周四种操作当成永久不变的功能上限。

**`DROP TABLE`** 删除整张表及其数据，与 `DROP COLUMN` 不同。仍在上方独立演示库中，可以运行：

```sql
DROP TABLE "swipes";
```

课堂 `schema0`～`schema7` 开头都有删表语句，是独立演示版本，不是保留旧数据的迁移步骤。复习后进入[官方 Psets](../psets/README.md)，再做[原创持续练习](../practice/README.md)。

## 复习自测

1. 为什么单表反复保存乘客、车站和余额会增加不一致机会？
2. `riders`、`stations`、`visits` 各自的一行分别代表什么？
3. SQLite 的 storage class 和 type affinity 有什么区别？
4. 不声明类型的列在 SQLite 中是什么 affinity？它为什么不等于严格类型检查？
5. `PRIMARY KEY`、`FOREIGN KEY` 分别解决什么问题？
6. `PRIMARY KEY ("rider_id", "station_id")` 限制的是每一列还是整个组合？
7. 为什么多次刷卡事件不能只用卡编号和车站编号做主键？
8. `NOT NULL`、`UNIQUE`、`DEFAULT`、`CHECK` 分别检查什么？
9. 为什么显式插入 `NULL` 不会触发 `DEFAULT`？
10. `CHECK` 条件结果为 `NULL` 时，为什么可能通过？
11. `ALTER TABLE RENAME`、`ADD COLUMN`、`RENAME COLUMN`、`DROP COLUMN` 分别改变什么？
12. 为什么不能把 `schema0`～`schema7` 当作同一数据库中的连续迁移执行？
13. SQLite 中常用什么方式表示 Boolean？这种表示有什么迁移边界？

## 官方资料与许可

本文依据 CS50 / Harvard University 官方课程进行中文整理，复用课堂 SQL 与插图；静态输入及结果对照为本地整理，SQLite 文档用于核对具体行为。本文保留结构演进和课堂源码路径，压缩重复中间版本和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地图片：[图片选择、重绘、官方原图与来源说明](images/README.md)。
- 署名与许可：课程材料及本文改编内容按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

参考文档：

- [CS50 SQL · Week 2 官方视频](https://cs50.harvard.edu/sql/weeks/2/)
- [CS50 SQL · Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)
- [SQLite · Datatypes 与 Type Affinity](https://www.sqlite.org/datatype3.html)
- [SQLite · CREATE TABLE、键与列约束](https://www.sqlite.org/lang_createtable.html)
- [SQLite · Foreign Key Support](https://www.sqlite.org/foreignkeys.html)
- [SQLite · ALTER TABLE](https://www.sqlite.org/lang_altertable.html)
