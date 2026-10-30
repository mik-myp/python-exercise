# DESE：学校与学区数据查询

[官方题目](https://cs50.harvard.edu/sql/psets/1/dese/) · [Week 1 练习入口](../README.md)

## 问题背景（Problem to Solve）

你刚成为马萨诸塞州中小学教育部（Department of Elementary and Secondary Education，简称 DESE）的数据分析员。DESE 负责监督全州的公立教育，确保每个孩子都能得到优质教育：遇到有经验的教师、获得充足的资源，并最终达到州规定的毕业要求。你的 SQL 技能可以帮助部门了解这些目标的落实情况。

本练习使用 `dese.db`，查询马萨诸塞州学校、学区、教育支出、毕业率和教职员工评价等数据，共 13 题。第 13 题保留官方开放要求，并提供一道具体的 AI 拟题。

## 练习文件（Distribution Code）

官方随题文件已放在当前目录，无需重新下载或解压。

- `dese.db`：随题数据库，查询时保持原始数据不变。
- `1.sql`～`13.sql`：各题的作答文件，每个文件写一条查询。
- [schema.sql](schema.sql)：从数据库导出的建表语句，仅供查看，无需执行。

从仓库根目录进入练习目录，并以只读方式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-1/psets/dese
sqlite3 -readonly dese.db
```

## 数据库结构（Schema）

学区是管理学校的教育行政单位，常与某个城镇相关，但不等同于城市。同一城市可以有多个学区；学校所在城市与学校所属学区也需要分清。

数据库通过以下字段关联各表。箭头表示左侧字段引用右侧编号，不表示每个对象一定有对应的统计记录。

```mermaid
flowchart LR
    S["schools.district_id"] --> D["districts.id"]
    E["expenditures.district_id"] --> D
    T["staff_evaluations.district_id"] --> D
    G["graduation_rates.school_id"] --> I["schools.id"]
```

毕业率属于学校，支出和教职员工评价属于学区。各表自己的 `id` 标识各自的记录，不能把它们都当作学区编号。不是每个学区都有支出或评价记录，也不是每所学校都有毕业率记录。

### 学区表：`districts`

| 字段 | 含义 |
|---|---|
| `id` | 学区编号 |
| `name` | 学区名称 |
| `type` | 学区类型：`Public School District` 为普通公立学区，`Charter District` 为特许学区 |
| `city` | 学区所在城市 |
| `state` | 学区所在州 |
| `zip` | 学区所在地区的邮政编码 |

### 学校表：`schools`

| 字段 | 含义 |
|---|---|
| `id` | 学校编号 |
| `district_id` | 所属学区编号，对应 `districts.id` |
| `name` | 学校名称 |
| `type` | 学校类型：`Public School` 为普通公立学校，`Charter School` 为特许学校 |
| `city` | 学校所在城市 |
| `state` | 学校所在州 |
| `zip` | 学校所在地区的邮政编码 |

特许学校也是美国公立教育体系的一部分，但 DESE 在本数据库中将其单独分类。下文用“普通公立”对应 `Public School` 或 `Public School District`；未限定类型或明确写“包括特许”时，不自行排除特许记录。类型应依据 `type` 字段判断，不能根据名称是否含有 `Public` 判断。

### 毕业率表：`graduation_rates`

| 字段 | 含义 |
|---|---|
| `id` | 毕业率统计记录编号 |
| `school_id` | 学校编号，对应 `schools.id` |
| `graduated` | 按时毕业的学生比例，取值范围为 0～100 |
| `dropped` | 毕业前辍学的学生比例，取值范围为 0～100 |
| `excluded` | 被开除的学生比例，取值范围为 0～100 |

### 支出表：`expenditures`

| 字段 | 含义 |
|---|---|
| `id` | 支出记录编号 |
| `district_id` | 学区编号，对应 `districts.id` |
| `pupils` | 该学区的在校学生人数 |
| `per_pupil_expenditure` | 该学区上一年度平均每名学生的教育支出，单位为美元 |

### 教职员工评价表：`staff_evaluations`

| 字段 | 含义 |
|---|---|
| `id` | 评价报告编号 |
| `district_id` | 学区编号，对应 `districts.id` |
| `evaluated` | 接受正式评价的学区教职员工比例 |
| `exemplary` | 获评“优秀”（exemplary）的学区教职员工比例 |
| `proficient` | 获评“胜任”（proficient）的学区教职员工比例 |
| `needs_improvement` | 获评“需要改进”（needing improvement）的学区教职员工比例 |
| `unsatisfactory` | 获评“不合格”（unsatisfactory）的学区教职员工比例 |

评价表中的比例也使用 0～100 的数值。所有比例字段中，`100` 表示 100%，无需再乘以 100。

官方还提醒：某些关系确实可以改用一张表实现，但本题需要使用现有结构，不必重新设计数据库。

## 作答要求（Specification）

每个编号 SQL 文件只写一条查询，只输出该题要求的数据。不要写死从数据库查到的某行 `id`：即使记录编号改变，查询也应成立。英文别名保留原有大小写、空格和连字符；没有要求排序的题目，不额外增加排序要求。

### [1.sql](1.sql) 〔L2〕

同事正在准备一张马萨诸塞州普通公立学校的地图。查询全州所有普通公立学校的名称和所在城市。

- 筛选 `schools.type` 为 `Public School` 的学校，排除单独分类的 `Charter School`。
- 依次输出学校名称、所在城市，共 2 列。

### [2.sql](2.sql) 〔L2〕

团队正在归档旧数据。查询已经停止运营的学区。

- 此类学区的 `name` 以英文标记 `(non-op)` 结尾，括号和连字符也是标记的一部分。
- 只输出学区名称，共 1 列。

### [3.sql](3.sql) 〔L2〕

马萨诸塞州议会想了解：上一年度，各学区平均每名学生的教育支出是多少？

- 对 `expenditures.per_pupil_expenditure` 中已有的生均支出记录求平均。
- 每条记录已经是一个学区的生均支出；这里再求这些平均值的平均值，各学区等权，不按学生人数加权，不自行排除特许学区。
- 只输出平均值，共 1 列，列名为 `Average District Per-Pupil Expenditure`；原题没有舍入要求。

### [4.sql](4.sql) 〔L2〕

有些城市的普通公立学校比其他城市多。查询普通公立学校数量最多的 10 个城市。

- 只统计 `schools.type` 为 `Public School` 的学校，按学校所在城市 `schools.city` 统计。
- 依次输出城市名称、普通公立学校数量，共 2 列。
- 按学校数量降序；数量相同时按城市名称升序。只返回前 10 行。

### [5.sql](5.sql) 〔L2〕

DESE 想了解哪些城市可能需要增设普通公立学校。查询普通公立学校数量不超过 3 所的城市。

- 只统计 `schools.type` 为 `Public School` 的学校，3 所也计入。
- 根据这些学校记录按 `schools.city` 分组，不另补数据库中没有此类学校记录的城市。
- 依次输出城市名称、普通公立学校数量，共 2 列。
- 按学校数量降序；数量相同时按城市名称升序。

### [6.sql](6.sql) 〔L2〕

DESE 想评估哪些学校达到了 100% 的按时毕业率。查询报告这一毕业率的学校。

- `graduation_rates.graduated` 为 `100`，包括 `Public School` 和 `Charter School`，不按类型排除学校。
- 只输出学校名称，共 1 列。

### [7.sql](7.sql) 〔L2〕

DESE 正在准备 Cambridge 学区的学校报告。查询该学区所辖学校的名称，包括普通公立学校和特许学校。

- 筛选学区名称 `districts.name` 恰为 `Cambridge` 的学区。
- Cambridge 这个城市中有多个学区，不能用学校或学区的 `city` 代替学区名称条件。
- 不按 `Public School` 或 `Charter School` 排除学校；只输出学校名称，共 1 列。

### [8.sql](8.sql) 〔L2〕

一位家长想让孩子进入学生较多的学区。查询各学区的名称及其在校学生人数。

- 人数来自 `expenditures.pupils`，不是该学区的学校数量。
- 覆盖有相应人数记录的学区，不限定为 `Public School District`，也不排除 `Charter District`。
- 依次输出学区名称、在校学生人数，共 2 列。

### [9.sql](9.sql) 〔L3〕

另一位家长希望孩子进入学生较少的学区。查询在校学生人数最少的学区。

- 根据 `expenditures.pupils` 比较人数，不限定学区类型。
- 如果多个学区并列最少，全部保留。
- 只输出学区名称，共 1 列。

### [10.sql](10.sql) 〔L2〕

在马萨诸塞州，学区教育支出的一部分来自对房屋等财产征收的地方税。查询生均支出最高的 10 个普通公立学区。

- 学区类型 `districts.type` 为 `Public School District`。
- 根据 `expenditures.per_pupil_expenditure` 找出生均支出最高的 10 个学区。
- 依次输出学区名称、生均支出，共 2 列。
- 原文没有明确规定输出的排序方向。本地可沿用生均支出降序以便查看，这不是新增的官方强制要求；不增加支出相同时的排序规则。

### [11.sql](11.sql) 〔L2〕

学校的教育支出和毕业率之间是否存在关系？查询各校名称、生均支出和按时毕业率。

- 假定每所学校的生均支出等于其所属学区的 `per_pupil_expenditure`。
- 依次输出学校名称、生均支出、按时毕业率 `graduated`，共 3 列。不限定学校类型。
- 按生均支出降序；支出相同时按学校名称升序。

### [12.sql](12.sql) 〔L3〕

一位家长请你推荐较好的普通公立学区。查询生均支出高于平均值，且获评“优秀”的教师比例也高于平均值的普通公立学区。

- 最终目标学区的 `districts.type` 为 `Public School District`。
- 生均支出比较 `expenditures.per_pupil_expenditure`；优秀比例比较 `staff_evaluations.exemplary`。“高于”均为严格大于，不包含等于平均值。
- **两个平均值分别基于两个独立的全表计算**：生均支出取 `expenditures` 的全部相应记录，优秀比例取 `staff_evaluations` 的全部相应记录，包括有记录的特许学区。不要先关联成同一批学区或筛选普通公立学区，再计算这两个平均值。
- 依次输出学区名称、生均支出、优秀比例，共 3 列。
- 先按优秀比例降序，再按生均支出降序。

官方提示：子查询可以放在 SQL 的许多位置，包括筛选条件中。例如，下面的通用示例比较某列的值与该列平均值；`table`、`column` 是占位名称，不是本题的表或字段：

```sql
SELECT "column" FROM "table"
WHERE "column" > (
    SELECT AVG("column")
    FROM "table"
);
```

### [13.sql](13.sql) 〔L4〕

官方要求：提出一个关于这些数据的问题，并用一条 SQL 查询回答，查询中至少使用一次 `JOIN` 或子查询。

本地具体问题见[第 13 题：AI 拟题](#第-13-题ai-拟题)，在 `13.sql` 中完成。

### 第 13 题：AI 拟题

找出**至少拥有 5 所普通公立学校的普通公立学区**，列出其中学校数量最多的 10 个学区。

- 数据涉及 `districts` 与 `schools`。学区类型为 `Public School District`，计数只包含类型为 `Public School` 的学校；5 所也计入。
- 按学区编号区分学区，不因名称相同而合并不同学区。
- 依次输出学区名称、该学区的普通公立学校数量；数量列命名为 `Number of Schools`。
- 先按数量降序，数量相同时按学区名称升序；只返回前 10 行。
- 保留官方要求：至少使用一次 `JOIN` 或子查询。

这是 AI 根据本周关联查询与分组知识拟定的具体问题，条件、别名和排序不是官方固定要求。请在 [13.sql](13.sql) 中自行完成，不需要再想一道题。

## 使用方法（Usage）

在练习目录中运行 `sqlite3 -readonly dese.db` 后，可执行：

```text
.headers on
.mode table
.read 1.sql
```

`.read FILENAME` 会执行指定 SQL 文件；测试其他题时，将 `1.sql` 换成对应文件名。也可以直接从终端运行：

```sh
sqlite3 -readonly -header -table dese.db < 1.sql
```

若要将查询结果重定向到文本文件，便于查看或统计行数：

```sh
sqlite3 -readonly dese.db < 1.sql > output.txt
wc -l output.txt
```

此处没有启用表头，默认每条结果记录占一行时，行数可用于粗略核对。再次重定向到 `output.txt` 会覆盖该文件。

## 自测方法（How to Test）

使用当前随题 `dese.db`，逐题核对输出列、筛选条件、必要别名和排序。以下行数不含表头；行列数一致不代表查询一定正确，聚合题的“1 行”也不代表统计值为 1。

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
| `13.sql`（AI 拟题，本地验证） | 2 | 10 |

第 1～12 题的规模来自官方说明；第 13 题为 AI 拟题的本地验证值。完成后可通知 AI 检查指定题号，检查意见直接在对话中说明。

## 致谢与来源（Acknowledgements）

本练习根据 CS50 / Harvard University 的 [DESE 官方题目](https://cs50.harvard.edu/sql/psets/1/dese/)、随题数据库结构及实际字段值整理为中文。教育数据来自[马萨诸塞州中小学教育部](https://www.doe.mass.edu/)的[公开数据集](https://profiles.doe.mass.edu/)。课程题目及本中文改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
