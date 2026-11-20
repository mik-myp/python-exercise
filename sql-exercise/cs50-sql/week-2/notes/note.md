# Week 2 · Designing（设计）复习讲义

最近更新：2026-11-20

表设计先回答“每一行记录什么”，再决定类型、键和约束。本周承接 [Week 1 的关系与键](../../week-1/notes/note.md#3-主键外键与关联表)，从记录粒度推导表结构和约束，最后观察已有结构怎样修改。回查设计选择可到[方法选择速查](#方法选择速查)。

Schema 描述数据库有哪些表、列和规则。设计从“每行代表什么”开始：一位乘客、一个车站、一次访问、一张交通卡、一次刷卡，都是不同的粒度。本页使用 SQLite，带有同名表的建表代码是不同快照，请分别在空的练习库观察；[课堂源码说明](../lecture-source/README.md)给出运行顺序。

<a href="images/initial-subway-table.jpg"><img src="images/initial-subway-table.jpg" alt="同一乘客姓名和车站名称随多次地铁进出记录重复保存" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

一次访问占一行没有问题，因为访问本身可以重复；问题在于每行都重复保存乘客和车站资料。资料一旦修改，旧行和新行可能出现不同名称，所以拆表是让每类事实由合适的记录负责。

## 课堂主线

### 1. 规范化与关系

**规范化**（normalizing）把事实放进合适的表中，减少同一资料重复维护的机会。课堂把乘客资料、车站资料和访问事实拆开，不是因为它们不能同时查询，而是因为它们有不同的身份和更新频率：

| 表 | 关键字段 | 一行代表什么 |
|---|---|---|
| `riders` | `id`、`name` | 一位乘客 |
| `stations` | `id`、`name`、`line` | 一个车站 |
| `visits` | `rider_id`、`station_id` | 某乘客对某车站的一次访问 |

乘客改名时只改 `riders` 的一行，不需要逐次修改访问记录；车站资料也留在 `stations`。`visits` 只引用它们，承担“谁去过哪里”的关系或事件事实。一位乘客可访问多站，一站也可被多位乘客访问，所以实体之间是多对多。下一步选键时，还要决定同一对乘客和车站能否重复记录。

### 2. `CREATE TABLE` 与类型

基本语法形态：

```text
CREATE TABLE 表名 (
    列名 类型 [列约束],
    ...,
    [表级约束]
);
```


`CREATE TABLE` 后写表名，括号内定义列：

```sql
CREATE TABLE "riders" (
    "id" INTEGER,
    "name" TEXT
);
```

**存储类别**（storage class）描述一个值实际怎样保存。SQLite 有五类；它回答的是“这个值落库时属于哪类”，不是“列名旁写了什么类型”：

| Storage class | 可保存的值 |
|---|---|
| `NULL` | 缺失值 |
| `INTEGER` | 整数 |
| `REAL` | 浮点数 |
| `TEXT` | 文本 |
| `BLOB` | 二进制字节 |

**类型亲和性**（type affinity）属于列，描述列收到值时倾向怎样转换。普通表有五种：

| 亲和性 | 常见行为 |
|---|---|
| `TEXT` | 数字通常转成文本 |
| `INTEGER` | 可转换的数字文本尝试转成整数 |
| `REAL` | 数值倾向以浮点形式表示 |
| `NUMERIC` | 可转换文本尝试转成整数或浮点数 |
| `BLOB` | 不主动按文本或数值规则转换 |

不要把列的类型亲和性当成每个值的存储类别。下面是 SQLite 普通表的转换示意，不是三条课堂数据：

| 列的亲和性 | 提交的值 | 可能保存为 | 原因 |
|---|---|---|---|
| `INTEGER` | 文本 `'25'` | 整数 `25` | 可按数字转换 |
| `INTEGER` | 文本 `'hello'` | 文本 `'hello'` | 无法按数字转换，仍可保留文本 |
| `TEXT` | 整数 `25` | 文本 `'25'` | 列倾向将数值转换为文本 |

所以 `INTEGER` 声明表达转换倾向，不等于“不是整数就拒绝”。存储类别描述最终的值，类型亲和性描述列处理输入的倾向；二者所处层面不同。

未声明类型的普通列具有 `BLOB` 亲和性：整数 `25` 仍是整数，文本 `'25'` 仍是文本，并非全都变成二进制。以 [SQLite 类型文档](https://www.sqlite.org/datatype3.html#determination_of_column_affinity)为准。需要拒绝某类值时，要把规则写成约束，而不能只看类型名。

SQLite 没有独立的布尔存储类别；常用 `0` / `1`，需要限制取值时再用 `CHECK`。

### 3. 主键、外键与组合规则

表级键约束的基本形态：

```text
PRIMARY KEY (列, ...)
FOREIGN KEY (本表列) REFERENCES 另一表 (被引用列)
```


类型说明值的形态，约束规定什么数据可以进入表；两者分别回答“怎样存”和“什么能存”：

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

需要核对官方 ER 图中的类型和关系线时，可点开下图放大阅读：

<a href="images/riders-stations-types.jpg"><img src="images/riders-stations-types.jpg" alt="官方 ER 图：乘客、访问和车站三张表带有字段类型和关系线" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

**主键**标识本表一行。业务属性本身稳定且唯一时可以作自然键；如果会变化或重名，可以用系统分配的代理键，另用约束保护业务上的唯一性。独立编号只防止两行共用同一编号，不防止业务事实重复；主键解决的是行的身份，不替代业务规则。

**外键**引用父表的主键或满足数据库要求的唯一键。每个 SQLite 连接都要确认已启用外键检查，声明外键本身不保证正在检查。启用后，非空引用值必须能找到父记录；如果关系必填，子表还需要 `NOT NULL`。外键只检查引用是否成立，不会自动执行连接查询，也不代表应用层权限检查。

若要记录“乘客是否到过某站”，同一组合只需保留一次，可以用复合主键限制整个组合唯一：

```sql
CREATE TABLE "visits" (
    "rider_id" INTEGER,
    "station_id" INTEGER,
    PRIMARY KEY ("rider_id", "station_id")
);
```

这会允许同一乘客对应不同车站、同一车站对应不同乘客，但不允许同一对编号出现两次。若要记录每一次访问，这反而会拒绝第二次合法事件；此时要给事件独立身份，而不是误把实体之间相同的关联当成重复事件。后面的刷卡表就按一次事件一行设计。

SQLite 的非整数单列主键、复合主键列仍可能允许 `NULL`；如果“有编号”是业务前提，应显式加 `NOT NULL`，不能只从 `PRIMARY KEY` 这几个词推断。

### 4. 列约束与刷卡事件

列约束的基本形态：

```text
列名 类型 [NOT NULL] [UNIQUE] [DEFAULT 值] [CHECK (条件)]
```


常见列约束；每条约束只解决表格中的一种输入边界：

| 写法 | 作用 | 边界 |
|---|---|---|
| `NOT NULL` | 值不能缺失 | 不拒绝空字符串 |
| `UNIQUE` | 非空值不能重复 | SQLite 允许多个 `NULL` |
| `DEFAULT 值` | 未提供该列时使用默认值 | 显式提供 `NULL` 不触发默认值 |
| `CHECK (条件)` | 限定范围或允许值 | 条件结果为 `NULL` 仍可能通过 |

当业务改为记录“哪张交通卡在何时、何站做了什么操作、金额是多少”，记录对象从“关系是否存在”变成“可重复发生的事件”，一行不能再只是“乘客到过车站”：

<a href="images/cards-swipes-stations.svg"><img src="images/cards-swipes-stations.svg" alt="每次刷卡事件都有独立编号，并关联交通卡和车站，记录动作、时间和金额" width="640" height="360" style="max-width:100%;height:auto;object-fit:contain;"></a>

可对照官方原图核对实体和关系线；完整约束以下方建表语句为准：

<a href="images/cards-swipes-relations.jpg"><img src="images/cards-swipes-relations.jpg" alt="官方 ER 图：交通卡、刷卡事件和车站三张实体之间的关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

最终课堂快照省略开头的删表语句：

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

每次刷卡有自己的 `id`，所以同一张卡在同一站可以多次产生事件；如果把卡和站的组合当主键，就会把第二次事件误判为重复。读完整定义时，把规则分别对应回字段：

- `type` 必须提供，且只能是三种动作之一；`NOT NULL` 处理缺失，`CHECK` 处理允许集合。
- 省略 `datetime` 才使用 `CURRENT_TIMESTAMP`，它产生 UTC 日期时间文本；`NUMERIC` 不会把这段文本自动变成时间戳。
- `card_id`、`station_id` 仍允许 `NULL`；若业务要求每次都关联卡和站，还需要 `NOT NULL`。

`NUMERIC` 不保证金额是精确十进制数，也不保证输入一定是数值；因此金额的精度要求不能只靠这个声明表达，迁移到其他 DBMS 时应使用对应的精确金额类型。

### 5. `ALTER TABLE`

课堂用到的结构删除和修改形态：

```text
DROP TABLE [IF EXISTS] 表名;

ALTER TABLE 表名 RENAME TO 新表名;
ALTER TABLE 表名 ADD COLUMN 列名 类型;
ALTER TABLE 表名 RENAME COLUMN 旧列名 TO 新列名;
ALTER TABLE 表名 DROP COLUMN 列名;
```

`DROP TABLE` 删除整张表和其中数据；`DROP COLUMN` 只删除一列。课堂 schema 文件开头的 `DROP TABLE IF EXISTS` 是先清掉旧演示结构再重建，因此不是保留旧数据的应用迁移。


课堂源码演示：

```sql
ALTER TABLE "visits" RENAME TO "swipes";
ALTER TABLE "swipes" ADD COLUMN "ttpe" TEXT;
ALTER TABLE "swipes" RENAME COLUMN "ttpe" TO "type";
ALTER TABLE "swipes" DROP COLUMN "type";
```

这段在已有 `visits` 表的练习库运行；不要接在上面的最终 `swipes` 快照建表之后，因为两者描述的不是同一个结构状态。`ttpe` 是演示重命名用的拼写错误。课堂源码到 `alter3.sql` 重命名列为止，最后的 `DROP COLUMN` 来自官方笔记。

修改已有结构时，语句能改变 schema 还不代表旧数据已经满足新规则：

- 新增 `NOT NULL` 列通常需要非空默认值；但启用外键时，SQLite 的新增 `REFERENCES` 列只能使用 `NULL` 默认值。先加可空引用列的练习见[校园选课 Q6](../practice/02-campus/README.md)，两类限制不能拼成一条语句；
- 删除列可能被主键、唯一约束或其他定义依赖阻止；
- 复杂迁移要按 SQLite 版本查阅官方文档，不能把本周语法当成永久功能上限。

需要保留数据时先从可恢复的副本试改：改前记下表结构和关键行，改后查它们是否仍在、值与引用是否符合新规则。命令能执行只说明 SQL 被接受；并不证明保留了想保留的数据。

课堂 `schema0`～`schema7` 是完整结构快照，不是能在同一数据库中连续执行并保留旧数据的迁移；运行细节见[课堂源码说明](../lecture-source/README.md)。这些脚本开头删除演示表，且未显式启用外键；真实库中删除被引用父表前，要先确认外键、子表数据和删除顺序，不能照抄课堂数据重建脚本。

### 6. Schema 语法与书写顺序

| 语句 | 书写顺序 |
|---|---|
| `CREATE TABLE` | 表名 → 列定义和列约束 → 表级主键 / 外键 / 复合约束 |
| 复合主键 | `PRIMARY KEY` → 括号内按约束需要的列顺序列出 |
| 外键 | `FOREIGN KEY` → 本表列 → `REFERENCES` → 被引用表和列 |
| `DROP TABLE` | `DROP TABLE` → 表名；可先写 `IF EXISTS` |
| `ALTER TABLE` | 表名 → 要执行的结构变化 |

列定义放在括号内，表级约束通常放在列定义之后。语法顺序只是可执行形式；业务上仍要先想清楚每张表的一行代表什么，再检查约束是否保护了这个粒度。

## 方法选择速查


### 1. 先读题四问

```text
每张表的一行是什么？
事实属于对象、关系还是事件？
哪个对象是“多”的一侧？
哪些规则必须由数据库强制执行？
```

### 2. 选择主结构

```text
A. 独立对象 → 各建一张实体表
B. 一对多 → 在“多”的一侧放外键
C. 多对多 → 建关联表或事件表
D. 事件可重复发生 → 事件表自己建主键
E. 值有预期形态 → 选类型亲和性
F. 规则必须强制 → NOT NULL / UNIQUE / DEFAULT / CHECK
G. 已有表结构变化 → ALTER TABLE
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| storage class vs type affinity | 前者是实际存储值类别；后者是列对输入的转换倾向 |
| `NOT NULL` vs非空字符串 | `NOT NULL` 拒绝缺失值，不拒绝 `''` |
| `UNIQUE` vs `NOT NULL` | 前者限制非空重复；后者要求必须提供值 |
| 主键 vs外键 | 前者标识本表一行；后者引用另一表记录 |
| 复合主键 vs每列唯一 | 复合主键限制组合唯一，不要求每个成员单独唯一 |
| 关系表 vs事件表 | 关系表常表示成员资格；事件表要允许多次发生 |
| `DEFAULT` vs显式 `NULL` | 未提供列值才用默认值 |
| `CHECK(NULL)` vs拒绝 | 条件结果为 `NULL` 时可能通过；必填先加 `NOT NULL` |
| `DROP COLUMN` vs `DROP TABLE` | 前者删列；后者删整张表和数据 |

### 4. 两个完整决策样例

#### 样例 1：记录“乘客是否到过某站”

- 读题：一行是一段乘客与车站的关系；同一组合只需要表达一次。
- 推理：这是成员资格，不是每次访问事件；可用 `(rider_id, station_id)` 复合主键。
- 结论：设计关系表，并按需要为两个编号补 `NOT NULL`。

#### 样例 2：记录“交通卡每次进站刷卡”

- 读题：一行是一次刷卡事件；同一张卡在同一站可以多次刷卡。
- 推理：不能用 `(card_id, station_id)` 做主键；事件需要自己的身份。
- 结论：建 `swipes` 事件表，用独立 `id` 做主键，用外键关联交通卡和车站，再用 `NOT NULL`、`CHECK` 和默认值约束事件字段。

## 来源

- [CS50 SQL · Week 2 官方视频](https://cs50.harvard.edu/sql/weeks/2/)
- [CS50 SQL · Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · CLI](https://www.sqlite.org/cli.html)
- [SQLite · Datatypes 与 Type Affinity](https://www.sqlite.org/datatype3.html)
- [SQLite · CREATE TABLE](https://www.sqlite.org/lang_createtable.html)
- [SQLite · Foreign Key Support](https://www.sqlite.org/foreignkeys.html)
- [SQLite · ALTER TABLE](https://www.sqlite.org/lang_altertable.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
