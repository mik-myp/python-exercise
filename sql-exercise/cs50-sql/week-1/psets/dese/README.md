# DESE：学校与学区数据查询

[官方题目](https://cs50.harvard.edu/sql/psets/1/dese/) · [Week 1 练习入口](../README.md)

## 问题背景

你刚加入马萨诸塞州中小学教育部（Department of Elementary and Secondary Education，简称 DESE）担任数据分析员。DESE 负责监督全州公立教育，确保孩子获得有经验的教师、充足的教育资源并达到州毕业要求。

本练习基于 `dese.db`，查询马萨诸塞州的学校、学区、教育支出、毕业率和教职员工评价等数据，共 13 题。第 13 题保留官方开放要求，并附有一道本地 AI 拟题。

## 数据库与文件

- `dese.db`：随题数据库，查询时保持只读。
- `1.sql`～`13.sql`：各题作答文件，每个文件写一条查询。
- [schema.sql](schema.sql)：导出的建表语句，仅供查阅，无需执行。

从项目根目录进入本目录并打开只读连接：

```sh
cd sql-exercise/cs50-sql/week-1/psets/dese
sqlite3 -readonly dese.db
```

## 表结构

学区是管理学校的教育行政单位，常与城镇相关但不等同于城市：同一城市可能有多个学区，学校所在城市与所属学区也要分清。

```mermaid
flowchart LR
    S["schools.district_id"] --> D["districts.id"]
    E["expenditures.district_id"] --> D
    T["staff_evaluations.district_id"] --> D
    G["graduation_rates.school_id"] --> I["schools.id"]
```

> **注意**：毕业率挂在**学校**名下，支出和教职员工评价挂在**学区**名下；各表自己的 `id` 只标识本表记录。并非每个学区都有支出或评价记录，也并非每所学校都有毕业率记录。

### `districts`（学区）

| 字段 | 含义 |
|---|---|
| `id` | 学区编号 |
| `name` | 学区名称 |
| `type` | 学区类型：`Public School District`（普通公立学区）、`Charter District`（特许学区） |
| `city` | 学区所在城市 |
| `state` | 学区所在州 |
| `zip` | 邮政编码 |

### `schools`（学校）

| 字段 | 含义 |
|---|---|
| `id` | 学校编号 |
| `district_id` | 所属学区编号，对应 `districts.id` |
| `name` | 学校名称 |
| `type` | 学校类型：`Public School`（普通公立学校）、`Charter School`（特许学校） |
| `city` | 学校所在城市 |
| `state` | 学校所在州 |
| `zip` | 邮政编码 |

> **提示**：特许学校同属美国公立体系，但本库将其单独分类。下文“普通公立”对应 `Public School` 或 `Public School District`；未限定类型或写明“包括特许”时不要自行排除。判断类型务必查 `type` 列，不要凭名称是否含 `Public`。

### `graduation_rates`（毕业率）

| 字段 | 含义 |
|---|---|
| `id` | 毕业率统计记录编号 |
| `school_id` | 学校编号，对应 `schools.id` |
| `graduated` | 按时毕业比例（0～100） |
| `dropped` | 毕业前辍学比例（0～100） |
| `excluded` | 被开除比例（0～100） |

### `expenditures`（教育支出）

| 字段 | 含义 |
|---|---|
| `id` | 支出记录编号 |
| `district_id` | 学区编号，对应 `districts.id` |
| `pupils` | 学区在校学生人数 |
| `per_pupil_expenditure` | 上一年度生均教育支出（美元） |

### `staff_evaluations`（教职员工评价）

| 字段 | 含义 |
|---|---|
| `id` | 评价报告编号 |
| `district_id` | 学区编号，对应 `districts.id` |
| `evaluated` | 接受正式评价的教职员工比例（0～100） |
| `exemplary` | 获评“优秀”（exemplary）的比例（0～100） |
| `proficient` | 获评“胜任”（proficient）的比例（0～100） |
| `needs_improvement` | 获评“需要改进”（needing improvement）的比例（0～100） |
| `unsatisfactory` | 获评“不合格”（unsatisfactory）的比例（0～100） |

所有比例字段中 `100` 即表示 100%，无需再乘以 100。官方亦说明：部分关系虽可合并建表，但本题直接使用现有结构，不必重新设计。

## 题目要求

每个编号 SQL 文件只写一条查询，只输出题目要求的列，不要写死查出的 `id`。英文别名保留原有大小写、空格和连字符；未要求排序的题目不额外强加排序。

### [1.sql](1.sql)

同事正在制作马萨诸塞州普通公立学校的地图。查询全州所有普通公立学校的名称和所在城市。

- 筛选 `schools.type = 'Public School'`，排除 `Charter School`。
- 依次输出学校名称、所在城市（共 2 列）。

### [2.sql](2.sql)

团队正在归档旧数据。查询已经停止运营的学区。

- 此类学区的 `name` 以英文标记 `(non-op)` 结尾（含括号与连字符）。
- 只输出学区名称（共 1 列）。

### [3.sql](3.sql)

马萨诸塞州议会想了解：上一年度，各学区平均每名学生的教育支出是多少？

- 对 `expenditures.per_pupil_expenditure` 中已有记录求平均（各学区等权，不按人数加权，不排除特许学区）。
- 只输出平均值（共 1 列），列名为 `Average District Per-Pupil Expenditure`；无需舍入。

### [4.sql](4.sql)

有些城市的普通公立学校比其他城市多。查询普通公立学校数量最多的 10 个城市。

- 只统计 `schools.type = 'Public School'`，按 `schools.city` 分组。
- 依次输出城市名称、普通公立学校数量（共 2 列）。
- 按数量降序，数量相同时按城市名称升序，只返回前 10 行。

### [5.sql](5.sql)

DESE 想了解哪些城市可能需要增设普通公立学校。查询普通公立学校数量不超过 3 所的城市。

- 只统计 `schools.type = 'Public School'`，3 所也计入；仅按这些学校记录的 `schools.city` 分组，不另补无记录的城市。
- 依次输出城市名称、普通公立学校数量（共 2 列）。
- 按数量降序，数量相同时按城市名称升序。

### [6.sql](6.sql)

DESE 想评估哪些学校达到了 100% 的按时毕业率。查询报告这一毕业率的学校。

- `graduation_rates.graduated = 100`，包括 `Public School` 和 `Charter School`。
- 只输出学校名称（共 1 列）。

### [7.sql](7.sql)

DESE 正在准备 Cambridge 学区的学校报告。查询该学区所辖学校的名称（包括普通公立学校和特许学校）。

- 筛选 `districts.name = 'Cambridge'`；Cambridge 市内存在多个学区，不能用 `city` 代替学区名称。
- 不按学校类型排除，只输出学校名称（共 1 列）。

### [8.sql](8.sql)

一位家长想让孩子进入学生较多的学区。查询各学区的名称及其在校学生人数。

- 人数取自 `expenditures.pupils`（不是学校数量），覆盖所有有记录的学区（含特许学区）。
- 依次输出学区名称、在校学生人数（共 2 列）。

### [9.sql](9.sql)

另一位家长希望孩子进入学生较少的学区。查询在校学生人数最少的学区。

- 依据 `expenditures.pupils` 比较，不限定学区类型；若多个学区并列最少，全部保留。
- 只输出学区名称（共 1 列）。

### [10.sql](10.sql)

在马萨诸塞州，学区教育支出的一部分来自地方房产税。查询生均支出最高的 10 个普通公立学区。

- 筛选 `districts.type = 'Public School District'`，按 `expenditures.per_pupil_expenditure` 找出最高的 10 个学区。
- 依次输出学区名称、生均支出（共 2 列）。
- 原题未规定输出排序方向，本地可按生均支出降序便于查看（非官方额外强制要求，不加同值次级排序）。

### [11.sql](11.sql)

学校的教育支出和毕业率之间是否存在关系？查询各校名称、生均支出和按时毕业率。

- 假定每所学校的生均支出等于其所属学区的 `per_pupil_expenditure`，不限定学校类型。
- 依次输出学校名称、生均支出、按时毕业率 `graduated`（共 3 列）。
- 按生均支出降序，支出相同时按学校名称升序。

### [12.sql](12.sql)

一位家长请你推荐较好的普通公立学区。查询生均支出高于平均值，且获评“优秀”的教师比例也高于平均值的普通公立学区。

- 目标学区须满足 `districts.type = 'Public School District'`；“高于”均为严格大于（`>`）。
- 生均支出比较 `expenditures.per_pupil_expenditure`，优秀比例比较 `staff_evaluations.exemplary`。
- 依次输出学区名称、生均支出、优秀比例（共 3 列）；先按优秀比例降序，再按生均支出降序。

> **注意**：两个平均值必须分别对 `expenditures` 和 `staff_evaluations` **各自独立全表计算**（包含有记录的特许学区），不能先关联或先筛选普通公立学区后再求平均。

官方提供的通用子查询示例（`table`、`column` 为占位符，非本题表名或字段）：

```sql
SELECT "column" FROM "table"
WHERE "column" > (
    SELECT AVG("column")
    FROM "table"
);
```

### [13.sql](13.sql)

官方要求：围绕本数据库提出一个问题，并用一条 SQL 查询回答，查询中至少使用一次 `JOIN` 或子查询。本地具体题目见下方 [第 13 题：AI 拟题](#第-13-题ai-拟题)。

### 第 13 题：AI 拟题

> 本题为本地 AI 拟定，用于落实官方第 13 题的开放要求；具体条件、别名和排序非官方固定规格。

找出**至少拥有 5 所普通公立学校的普通公立学区**，列出其中学校数量最多的 10 个学区。

- 涉及 `districts` 与 `schools`：学区类型为 `Public School District`，仅统计类型为 `Public School` 的学校（5 所也计入）。
- 按学区编号分组，避免同名学区被错误合并。
- 依次输出学区名称、普通公立学校数量（列名为 `Number of Schools`）。
- 按数量降序、同数量按学区名称升序，只返回前 10 行；至少使用一次 `JOIN` 或子查询。

## 运行与自测

进入 SQLite 后执行单题：

```text
.headers on
.mode table
.read 1.sql
```

也可直接从终端运行或重定向统计行数（无表头，再次重定向会覆盖 `output.txt`）：

```sh
sqlite3 -readonly -header -table dese.db < 1.sql
sqlite3 -readonly dese.db < 1.sql > output.txt && wc -l output.txt
```

以下预期行数不含表头（1～12 题来自官方说明，13 题为本地 AI 拟题验证值）：

| 文件 | 预期列数 | 预期行数 |
|---|---|---|
| `1.sql` | 2 | 1761 |
| `2.sql` | 1 | 121 |
| `3.sql` | 1 | 1 |
| `4.sql` | 2 | 10 |
| `5.sql` | 2 | 201 |
| `6.sql` | 1 | 9 |
| `7.sql` | 1 | 17 |
| `8.sql` | 2 | 396 |
| `9.sql` | 1 | 1 |
| `10.sql` | 2 | 10 |
| `11.sql` | 3 | 391 |
| `12.sql` | 3 | 65 |
| `13.sql`（AI 拟题） | 2 | 10 |

## 来源与许可

本说明根据 CS50 / Harvard University 的 [DESE 官方题目](https://cs50.harvard.edu/sql/psets/1/dese/)与随题数据库整理。教育数据来自[马萨诸塞州中小学教育部](https://www.doe.mass.edu/)的[公开数据集](https://profiles.doe.mass.edu/)。课程题目及本中文改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
