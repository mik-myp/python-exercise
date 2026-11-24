# Week 2 · Designing（表设计与约束）

最近更新：2026-11-24

表设计先定清**每张表的一行代表什么**，再用类型和约束把业务规则钉进数据库。做题回查可直接跳到 [方法选择速查](#方法选择速查)。

> **前置与准备**：承接 [Week 1 主外键与关系](../../week-1/notes/note.md#3-主键外键与关联表)。本周课堂源码含多组同名表的演进快照（`schema0`～`schema7`、`alter0`～`alter3`），请在独立空库中分段观察，运行顺序见 [课堂源码说明](../lecture-source/README.md)。

---

## 1. 规范化与行粒度

把乘客、车站和每次乘车全塞进一张大表时，同一乘客姓名和车站线路会随每次进站反复拷贝：

<a href="images/initial-subway-table.jpg"><img src="images/initial-subway-table.jpg" alt="同一乘客姓名和车站名称随多次地铁进出记录重复保存" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

问题不在“一次访问占一行”（访问本身可以重复发生），而在于把**实体资料**和**访问事实**混在了一起——一旦车站改名或乘客改名，漏改一行就会造成数据分裂。

**规范化（Normalizing）** 按对象身份与变化频率拆表，让每张表只负责一种粒度：

| 表 | 关键字段 | 一行代表什么 |
|---|---|---|
| `riders` | `id`、`name` | 一位乘客 |
| `stations` | `id`、`name`、`line` | 一个车站 |
| `visits` | `rider_id`、`station_id` | 某位乘客对某座车站的访问关联 |

乘客与车站是多对多关系：`riders` 和 `stations` 各自只存一份实体资料，`visits` 只通过编号引用两端。

---

## 2. `CREATE TABLE`、存储类别与类型亲和性

基本建表语法（先在课堂 `schema1.sql` 中为列加上类型）：

```sql
CREATE TABLE "riders" (
    "id" INTEGER,
    "name" TEXT
);

CREATE TABLE "stations" (
    "id" INTEGER,
    "name" TEXT,
    "line" TEXT
);
```

在 SQLite 中，必须严格分清两个极易混淆的概念——**存储类别（Storage Class）** 与 **类型亲和性（Type Affinity）**：

- **存储类别（属于单个值）**：回答“这个值落盘时实际按哪种格式存”，共 5 种：`NULL`、`INTEGER`、`REAL`、`TEXT`、`BLOB`。
- **类型亲和性（属于列定义）**：回答“列收到输入时**倾向**转换成什么”，普通表也有 5 种：`TEXT`、`INTEGER`、`REAL`、`NUMERIC`、`BLOB`。

用三组输入对照 SQLite 普通表的动态类型行为：

| 列声明的亲和性 | 写入的值 | 实际保存结果 | 原因 |
|---|---|---|---|
| `INTEGER` | `'25'` | 整数 `25` | 可无损转为整数，按亲和性转换 |
| `INTEGER` | `'hello'` | **文本 `'hello'`** | 无法转成数字，SQLite 普通表**不会报错拒绝**，原样保留文本 |
| `TEXT` | `25` | 文本 `'25'` | 数值按列倾向转为文本 |

**三个容易踩的方言细节**：

- **无类型列（如 `schema0.sql` 的 `"id", "name"`）**：具有 `BLOB` 亲和性——不做主动转换，传整数存整数、传文本存文本，并非把所有值转成二进制。
- **没有独立 `BOOLEAN` 存储类别**：SQLite 把 `TRUE`/`FALSE` 存成整数 `1`/`0`，要限制只能存 `0` 或 `1` 需加 `CHECK` 约束。
- **类型名 ≠ 硬拦截**：在普通 SQLite 表（未加 `STRICT`）中，声明 `INTEGER` 只表达转换倾向；要真正拦截非法数据，必须依靠下面的**约束**。

---

## 3. 主键、外键与“关系表 vs 事件表”

给三张表补上表级 `PRIMARY KEY` 与 `FOREIGN KEY`（对应 `schema2.sql`）：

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

<a href="images/riders-stations-types.jpg"><img src="images/riders-stations-types.jpg" alt="官方 ER 图：乘客、访问和车站三张表带有字段类型和关系线" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

### 主键与外键的核心边界

- **自然键 vs 代理键**：业务编码若稳定唯一可作自然键；若可能变更或重名，用系统分配的整数 `id` 作代理主键，再用 `UNIQUE` 单独约束业务唯一性。
- **SQLite 外键默认关闭**：建表写了 `FOREIGN KEY` **不代表正在检查**——每个新数据库连接都必须执行 `PRAGMA foreign_keys = ON;` 才会拦截悬空引用。
- **外键不自带 `NOT NULL`**：外键列默认允许写入 `NULL`；如果业务要求每条子记录都必须有父对象，须同时声明 `NOT NULL`。

### 复合主键（关系表）vs 独立主键（事件表）

如果只关心“某位乘客是否到过某站”（同一对关系只记一次），可用复合主键约束组合唯一：

```sql
CREATE TABLE "visits" (
    "rider_id" INTEGER NOT NULL,
    "station_id" INTEGER NOT NULL,
    PRIMARY KEY ("rider_id", "station_id")
);
```

- **复合主键约束的是整组配对**：允许 `(1, 10)` 和 `(1, 20)` 并存，只拒绝第二次插入 `(1, 10)`。
- **SQLite 主键空值陷阱**：除 `INTEGER PRIMARY KEY` 外，SQLite 历史兼容规则允许非整数主键或复合主键成员写入 `NULL`——务必显式补上 `NOT NULL`。
- **何时不能用复合主键？** 一旦需求变成“记录每次刷卡进出站”，同一人同一站会反复发生多次，复合主键反而会把第二次正常乘车拒之门外；此时必须改成带独立事件 `id` 的**事件表**。

---

## 4. 列约束与刷卡事件模型（`swipes`）

列约束紧跟在列类型之后，每一种只守住一道边界：

| 约束写法 | 拦截什么 | 容易漏掉的边界 |
|---|---|---|
| `NOT NULL` | 拒绝缺失值 `NULL` | **不拒绝空字符串 `''`**（禁空串需配 `CHECK (length(col) > 0)`） |
| `UNIQUE` | 拒绝非空重复值 | SQLite 中多个 `NULL` 互不相等，允许并存 |
| `DEFAULT 值` | **省略该列**时自动填入默认值 | **显式传入 `NULL` 不会触发 `DEFAULT`**（若无 `NOT NULL` 会直接存 `NULL`） |
| `CHECK (条件)` | 拒绝条件求值为**假（0）**的输入 | 条件求值为 **`NULL`（未知）时视为通过**！必填字段须搭配 `NOT NULL` |

课堂后半段（`schema4`～`schema7.sql`）将实名乘客改为匿名交通卡 `cards`，并把 `visits` 升级为每次刷卡一行、带独立主键的事件表 `swipes`：

<a href="images/cards-swipes-stations.svg"><img src="images/cards-swipes-stations.svg" alt="每次刷卡事件都有独立编号，并关联交通卡和车站，记录动作、时间和金额" width="640" height="360" style="max-width:100%;height:auto;object-fit:contain;"></a>

<a href="images/cards-swipes-relations.jpg"><img src="images/cards-swipes-relations.jpg" alt="官方 ER 图：交通卡、刷卡事件和车站三张实体之间的关系" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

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

逐项拆解 `swipes` 的约束配合：

- `id`：独立事件主键，同一张卡在同一站可产生任意多条刷卡记录。
- `type`：`NOT NULL` 防缺失，`CHECK (... IN (...))` 限定三种合法动作。
- `datetime`：省略时由 `CURRENT_TIMESTAMP` 自动生成 UTC 时间文本（`YYYY-MM-DD HH:MM:SS`）。
- `amount`：`CHECK ("amount" != 0)` 拦住 `0` 金额；注意 SQLite 的 `NUMERIC` 并非定点十进制，迁移到 PostgreSQL / MySQL 时金额列应换用 `NUMERIC(p, s)` / `DECIMAL(p, s)`（或以分为单位存整数）。
- `card_id` / `station_id`：课堂原稿未写 `NOT NULL`；若业务不允许脱离卡或车站的刷卡，应补上 `NOT NULL`。

---

## 5. 删表与改表：`DROP TABLE` vs `ALTER TABLE`

当库里已有表和数据、不能推倒重来时，用 `ALTER TABLE` 原地演进结构（对照 `alter0`～`alter3.sql` 及官方笔记）：

```sql
-- 1. 删整张表（表结构与表内数据一并清空，不可逆）
DROP TABLE IF EXISTS "riders";

-- 2. 重命名表
ALTER TABLE "visits" RENAME TO "swipes";

-- 3. 新增列（课堂故意拼错成 ttpe，演示下一步改名）
ALTER TABLE "swipes" ADD COLUMN "ttpe" TEXT;

-- 4. 重命名列
ALTER TABLE "swipes" RENAME COLUMN "ttpe" TO "type";

-- 5. 仅删除单列（保留表与其余列数据）
ALTER TABLE "swipes" DROP COLUMN "type";
```

**修改已有表结构的三个实战坑点**：

1. **快照脚本 ≠ 生产迁移**：课堂 `schema0`～`schema7` 开头都写了 `DROP TABLE IF EXISTS` 清表重建，只适合空库演示；真实业务迭代必须保留历史数据。
2. **`ADD COLUMN` 的旧行兼容限制**：给非空表新增 `NOT NULL` 列时必须提供非空 `DEFAULT`；而在开启外键检查的 SQLite 中，新增带 `REFERENCES` 外键的列默认值又只能为 `NULL`——两者不能硬塞进同一条 `ADD COLUMN`（参见 [校园选课练习 Q6](../practice/02-campus/README.md)）。
3. **被依赖列无法直接 `DROP COLUMN`**：主键列、`UNIQUE` 列或被其他约束/索引引用的列，SQLite 会拒绝直接删除。

---

## 6. DDL 语句书写顺序

| 语句 | 书写顺序 |
|---|---|
| `CREATE TABLE` | `CREATE TABLE 表名 (` → 各列 `列名 类型 [列约束]` → 表级 `PRIMARY KEY` / `FOREIGN KEY` / `UNIQUE` / `CHECK` `)` |
| 复合主键 | `PRIMARY KEY ("列1", "列2")`（作为表级约束写在列定义之后） |
| 表级外键 | `FOREIGN KEY ("本表列") REFERENCES "父表" ("父表列")` |
| `DROP TABLE` | `DROP TABLE [IF EXISTS] "表名";` |
| `ALTER TABLE` | `ALTER TABLE "表名"` → `RENAME TO` / `ADD COLUMN` / `RENAME COLUMN` / `DROP COLUMN` |

---

## 方法选择速查

### 读题四问

```text
每张表的一行代表什么？    → 实体、静态关系，还是可重复发生的事件
关系是 1:N 还是 M:N？     → 1:N 外键放“多”侧；M:N 拆关联表或事件表
同一配对能否重复出现？    → 只记一次用复合主键；可发生多次用独立事件 id
哪些脏数据必须由库拦住？  → NOT NULL / UNIQUE / DEFAULT / CHECK / FOREIGN KEY
```

### 主结构选择

```text
A. 独立业务对象          → 各自建实体表（代理主键 id + 业务 UNIQUE）
B. 一对多归属            → 在“多”的一侧加外键列引用父表主键
C. 多对多成员资格（不重）→ 关联表 + PRIMARY KEY (左外键, 右外键)
D. 多对多业务事件（可重）→ 事件表 + 独立 id 主键 + 两侧外键 + 时间/金额列
E. 缺省值与取值范围保护  → NOT NULL + DEFAULT + CHECK
F. 保数据调整既有表结构  → ALTER TABLE（在副本库先试改并核对旧数据）
```

### 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| 存储类别 vs 类型亲和性 | 前者是单个值的落盘类型；后者是列对输入值的转换倾向（非硬拒绝） |
| `NOT NULL` vs 非空文本 | `NOT NULL` 只拦 `NULL`，拦不住空字符串 `''` |
| `DEFAULT` vs 显式 `NULL` | 只有省略该列时才用 `DEFAULT`；显式传 `NULL` 不会触发默认值 |
| `CHECK` 遇 `NULL` | `CHECK` 只拒绝结果为假（0）的值，结果为 `NULL` 会放行；必填须配 `NOT NULL` |
| 复合主键 vs 两列各加 `UNIQUE` | 复合主键只要求“配对组合”不重复；两列各加 `UNIQUE` 会变成 1:1 |
| 关系表 vs 事件表 | “到没到过某站”用复合主键；“每次进出站刷卡”必须用独立事件主键 |
| 声明外键 vs 外键生效 | SQLite 每个新连接都须执行 `PRAGMA foreign_keys = ON;` 才会真正检查 |
| `DROP COLUMN` vs `DROP TABLE` | 前者只删一列；后者连表带数据整张删除 |

### 决策样例

**样例 1：记录“乘客去过哪些车站”（不计次数）**

- 一行是一条“乘客—车站”足迹关系，同一组合只需存一次。
- 建 `visits("rider_id" INTEGER NOT NULL, "station_id" INTEGER NOT NULL)`，设表级 `PRIMARY KEY ("rider_id", "station_id")` 与两条外键。

**样例 2：记录“交通卡每次进站、出站与充值流水”**

- 一行是一次刷卡事件，同一张卡在同一车站会反复发生多次，不能拿 `(card_id, station_id)` 当主键。
- 建 `swipes` 表，设独立主键 `"id"`，外键关联 `cards` 与 `stations`，再用 `NOT NULL`、`DEFAULT CURRENT_TIMESTAMP` 与 `CHECK` 约束动作枚举和非零金额。

---

## 来源

- [CS50 SQL · Week 2 官方视频](https://cs50.harvard.edu/sql/weeks/2/)
- [CS50 SQL · Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)
- [本地课堂源码](../lecture-source/README.md) · [图片来源说明](images/README.md)
- [SQLite · Datatypes 与 Type Affinity](https://www.sqlite.org/datatype3.html) · [CREATE TABLE](https://www.sqlite.org/lang_createtable.html) · [Foreign Keys](https://www.sqlite.org/foreignkeys.html) · [ALTER TABLE](https://www.sqlite.org/lang_altertable.html)

课程材料来自 CS50 / Harvard University，按 [课程许可](https://cs50.harvard.edu/sql/license/) 采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文为中文复习笔记，非官方笔记 1:1 翻译。
