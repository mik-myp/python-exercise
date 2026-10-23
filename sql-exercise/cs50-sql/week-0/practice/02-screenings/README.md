# 社区放映安排：Week 0 原创练习

本套共 8 题，全部为 **AI 原创**，不是官方 Psets 的翻译或变体。重点：连续日期、离散年份、AND/OR 与日期端点。题目和固定数据均独立设计；只核对 [CS50 SQL Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/) 的知识范围，没有复制题目或数据。

## 使用顺序

按“视频 → 自己简易笔记 → AI 润色 → 复习 → 本周官方 Psets → 额外 practice”使用。可以每天少量完成，可以按题或按部分题号请求 AI 检查，无需等整套写完；按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套。可选的表达或性能优化不阻止通过。反馈直接在对话中给出，不生成 review.md，不覆盖你的作答。

本套使用单表 `screenings`，没有外键或表间关系，不需要自行设计表。**一条原始数据表示一场放映**，主键 `id` 标识记录；显示名或标题可重复，不能据此合并身份。每题自行决定输出形态。所有列都没有默认值；可空值只用 SQL NULL，不用空字符串代替。文本比较和排序使用 SQLite 默认 BINARY，LIKE 使用 SQLite 默认 ASCII 字母不区分大小写规则，不需改 PRAGMA。只计算数值，不要求格式化补零，例如 4.0 与 4 在数值比较中等价。

## 建库、输入自测和读取作答

在终端进入本套目录（从仓库根目录执行）：

```sh
cd sql-exercise/cs50-sql/week-0/practice/02-screenings
```

首次建库，或需要恢复固定输入时执行：

```sh
sqlite3 -bail practice.db < setup.sql
```

**会重置此题组练习库中的 `screenings` 表及全部数据，不会改动 `1.sql`～`8.sql` 的作答。** 本套目录的 `practice.db` 是独立库，各套不能共用一个数据库。项目不附带 `.db`；`setup.sql` 的事务、删除、建表、插入都是现成脚手架，不要求掌握写入或设计知识。

独立运行输入自测（不必先读取你的作答）：

```sh
sqlite3 -bail practice.db < self-test.sql
```

成功时有三条检查：`integrity_ok` 的 expected/actual 为 1/1，`schema_ok` 为 8/8，`row_count_ok` 为 18/18；三条的 `ok` 都为 1。失败时 `-bail` 会以非零状态结束。它核对结构、输入数量和 SQLite 完整性，**不能判题，也不能保证输入值未被改动**；如果误改了数据请重建。数量与结构不是题目答案，不应据此判断作答正确。

编辑 `1.sql` 后执行，例如：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

将文件名换为 `2.sql`～`8.sql` 即可。空白作答文件执行后没有结果是正常的；零行查询通常也不显示表头，并不代表输出列要求被取消。查看原表结构可用：

```sh
sqlite3 -bail practice.db '.schema screenings'
```

`.gitignore` 忽略本地数据库及约定的临时输出，固定输入、自测、题目与作答文件正常保留。

## 数据字典与关系

输入表为 `screenings`：**18 行 × 8 列**。下表是字段结构，不是查询的预期结果。

| 字段 | 类型 | 可空 | 含义与边界 |
|---|---|---|---|
| `id` | `INTEGER` | 否 | 放映场次编号；主键 |
| `title` | `TEXT` | 否 | 影片名；同一影片可有多场 |
| `starts_on` | `TEXT` | 是 | 放映日期，统一 YYYY-MM-DD；待定为 NULL |
| `release_year` | `INTEGER` | 是 | 影片发行年份，独立于放映日期；未知为 NULL |
| `language` | `TEXT` | 否 | 语言：English（英语）、French（法语）、Korean（韩语） |
| `venue` | `TEXT` | 否 | 放映厅：Hall A、Hall B、Hall C |
| `price` | `REAL` | 是 | 票价，元，0 表示免费；待定为 NULL |
| `seats_left` | `INTEGER` | 是 | 余票数，0 表示售罄；未知为 NULL |


无其他表，也无连接要求。数据包含同值、重复显示名、NULL 或零值等边界；使用题目给出的英文原值，不把中文辅助说明当作查询值。

## 作答范围

仅使用 Week 0 单表 SELECT、WHERE、AND/OR/NOT、常量 IN、NULL 判断、LIKE、BETWEEN、ORDER BY、LIMIT/OFFSET、别名、逐行表达式、COUNT/SUM/AVG/MIN/MAX、ROUND 与 DISTINCT。每题写一条只读查询；不使用 JOIN、GROUP BY、HAVING、子查询、集合操作、WITH 或窗口函数。后续知识不属于本套要求。输出列名及列顺序必须符合题意，未要求的列不要附加；每题独立读取原始表，不依赖其他题的中间结果。

下列行列数只适用于未改动的固定输入，不能代替完整结果、列名、排序、NULL 和端点检查；**不提供完整结果或参考 SQL**。

### 1. 连续两年的放映日历（AI 原创）

- **一行代表**：一场放映；同片不同场次分别保留。
- **输出列及顺序**：`screening_id` → `title` → `starts_on`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：按 starts_on 筛选连续日期区间：2024-01-01 至 2025-12-31，包含起止两天及区间内所有日期；不按 release_year 筛选。id 别名 screening_id。
- **NULL 与零值**：starts_on 为 NULL 的场次排除；发行年份、票价或余票未知不影响。
- **排序与范围**：starts_on 升序，同一天 screening_id 升序；不限数量。
- **固定数据下的预期形状**：14 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 2. 仅两个发行年份（AI 原创）

- **一行代表**：一场放映，不按影片去重。
- **输出列及顺序**：`screening_id` → `title` → `release_year` → `starts_on`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：release_year 仅取 2019 年或 2023 年；2020、2021、2022 年不在范围内。对 starts_on 不设日期范围；id 别名 screening_id。
- **NULL 与零值**：release_year 为 NULL 排除；starts_on 为 NULL 仍保留并原样输出。
- **排序与范围**：release_year 升序，同年 screening_id 升序；不限数量。
- **固定数据下的预期形状**：9 行 × 4 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 3. 两种语言共用购票条件（AI 原创）

- **一行代表**：一场可按当前价格购票的放映。
- **输出列及顺序**：`screening_id` → `language` → `price` → `seats_left`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：语言是 English 或 French；无论哪种语言，都必须 price 不超过 30 元（含 30）且 seats_left 大于 0。不限制日期；id 别名 screening_id。
- **NULL 与零值**：price 或 seats_left 为 NULL 排除；starts_on、release_year 为 NULL 不单独排除。
- **排序与范围**：price 升序，再 seats_left 降序，最后 screening_id 升序；不限数量。
- **固定数据下的预期形状**：7 行 × 4 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 4. 两个厅的年度安排（AI 原创）

- **一行代表**：一场放映。
- **输出列及顺序**：`screening_id` → `starts_on` → `venue`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：venue 是 Hall A 或 Hall B，且两种厅都必须满足 starts_on 位于 2024-01-01 至 2024-12-31 的连续区间，包含起止两天；id 别名 screening_id。
- **NULL 与零值**：starts_on 为 NULL 排除；其他可空列不影响，不要求余票或票价已知。
- **排序与范围**：starts_on 升序，同一天 screening_id 升序；不限数量。
- **固定数据下的预期形状**：8 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 5. 闰日与次日（AI 原创）

- **一行代表**：一场放映。
- **输出列及顺序**：`screening_id` → `title` → `starts_on`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：starts_on 位于 2024-02-29 至 2024-03-01 的连续区间，包含这两天；id 别名 screening_id。不要求调用日期函数。
- **NULL 与零值**：starts_on 为 NULL 排除；price、seats_left、release_year 是否为 NULL 均不影响。
- **排序与范围**：starts_on 升序，同一天 screening_id 升序；不限数量。
- **固定数据下的预期形状**：2 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 6. 已确定但不在该区间内（AI 原创）

- **一行代表**：一场日期已确定的放映。
- **输出列及顺序**：`screening_id` → `starts_on`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：starts_on 已知，且不在 2024-01-01 至 2025-12-31 的连续区间内；该区间包含两端，所以正好在端点的场次不输出。id 别名 screening_id。
- **NULL 与零值**：待定日期 NULL 不算区间外，必须排除；其他可空值不影响。
- **排序与范围**：starts_on 升序，同一天 screening_id 升序；不限数量。
- **固定数据下的预期形状**：3 行 × 2 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 7. 需要进一步确认的低价场次（AI 原创）

- **一行代表**：一场符合两项组合条件的放映。
- **输出列及顺序**：`screening_id` → `price` → `seats_left`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：第一项：price 未知，或 price 不超过 30 元（含 30）；第二项：seats_left 未知，或 seats_left 等于 0。两项必须同时满足，不限制语言和日期。id 别名 screening_id。
- **NULL 与零值**：本题明确把 NULL 作为上述“未知”分支接纳；0 是已知数值，不等同于 NULL。输出中 NULL 保留原值。
- **排序与范围**：screening_id 升序；不限数量。
- **固定数据下的预期形状**：4 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 8. 待定日期清单（AI 原创）

- **一行代表**：一场尚未确定日期的放映。
- **输出列及顺序**：`screening_id` → `title` → `starts_on`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：仅筛选 starts_on 待定的记录；id 别名 screening_id。不要把票价免费或余票为 0 误作日期待定。
- **NULL 与零值**：待定日期以 NULL 表示；其他列未知与否不影响，starts_on 输出原始 NULL。
- **排序与范围**：screening_id 升序；不限数量。
- **固定数据下的预期形状**：1 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。
