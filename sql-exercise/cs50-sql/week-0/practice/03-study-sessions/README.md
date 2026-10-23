# 学习时段记录：Week 0 原创练习

本套共 8 题，全部为 **AI 原创**，不是官方 Psets 的翻译或变体。重点：逐行表达式、浮点除法、NULL 传播与稳定分页。题目和固定数据均独立设计；只核对 [CS50 SQL Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/) 的知识范围，没有复制题目或数据。

## 使用顺序

按“视频 → 自己简易笔记 → AI 润色 → 复习 → 本周官方 Psets → 额外 practice”使用。可以每天少量完成，可以按题或按部分题号请求 AI 检查，无需等整套写完；按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套。可选的表达或性能优化不阻止通过。反馈直接在对话中给出，不生成 review.md，不覆盖你的作答。

本套使用单表 `sessions`，没有外键或表间关系，不需要自行设计表。**一条原始数据表示一次学习时段**，主键 `id` 标识记录；显示名或标题可重复，不能据此合并身份。每题自行决定输出形态。所有列都没有默认值；可空值只用 SQL NULL，不用空字符串代替。文本比较和排序使用 SQLite 默认 BINARY，LIKE 使用 SQLite 默认 ASCII 字母不区分大小写规则，不需改 PRAGMA。只计算数值，不要求格式化补零，例如 4.0 与 4 在数值比较中等价。

## 建库、输入自测和读取作答

在终端进入本套目录（从仓库根目录执行）：

```sh
cd sql-exercise/cs50-sql/week-0/practice/03-study-sessions
```

首次建库，或需要恢复固定输入时执行：

```sh
sqlite3 -bail practice.db < setup.sql
```

**会重置此题组练习库中的 `sessions` 表及全部数据，不会改动 `1.sql`～`8.sql` 的作答。** 本套目录的 `practice.db` 是独立库，各套不能共用一个数据库。项目不附带 `.db`；`setup.sql` 的事务、删除、建表、插入都是现成脚手架，不要求掌握写入或设计知识。

独立运行输入自测（不必先读取你的作答）：

```sh
sqlite3 -bail practice.db < self-test.sql
```

成功时有三条检查：`integrity_ok` 的 expected/actual 为 1/1，`schema_ok` 为 8/8，`row_count_ok` 为 16/16；三条的 `ok` 都为 1。失败时 `-bail` 会以非零状态结束。它核对结构、输入数量和 SQLite 完整性，**不能判题，也不能保证输入值未被改动**；如果误改了数据请重建。数量与结构不是题目答案，不应据此判断作答正确。

编辑 `1.sql` 后执行，例如：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

将文件名换为 `2.sql`～`8.sql` 即可。空白作答文件执行后没有结果是正常的；零行查询通常也不显示表头，并不代表输出列要求被取消。查看原表结构可用：

```sh
sqlite3 -bail practice.db '.schema sessions'
```

`.gitignore` 忽略本地数据库及约定的临时输出，固定输入、自测、题目与作答文件正常保留。

## 数据字典与关系

输入表为 `sessions`：**16 行 × 8 列**。下表是字段结构，不是查询的预期结果。

| 字段 | 类型 | 可空 | 含义与边界 |
|---|---|---|---|
| `id` | `INTEGER` | 否 | 一次学习时段的编号；主键 |
| `learner` | `TEXT` | 否 | 学习者显示名；同一人可有多次时段，不按姓名合并 |
| `topic` | `TEXT` | 否 | 主题：SQL 或 Python |
| `study_date` | `TEXT` | 否 | 学习日期，YYYY-MM-DD |
| `planned_minutes` | `INTEGER` | 否 | 计划分钟数，正整数，不为 0 |
| `actual_minutes` | `INTEGER` | 是 | 实际分钟数；0 表示未实际学习，未知为 NULL |
| `pages_read` | `INTEGER` | 是 | 阅读页数；0 表示已知没读，未知为 NULL |
| `quality` | `REAL` | 是 | 自评质量分，0～5，未填为 NULL |


无其他表，也无连接要求。数据包含同值、重复显示名、NULL 或零值等边界；使用题目给出的英文原值，不把中文辅助说明当作查询值。

## 作答范围

仅使用 Week 0 单表 SELECT、WHERE、AND/OR/NOT、常量 IN、NULL 判断、LIKE、BETWEEN、ORDER BY、LIMIT/OFFSET、别名、逐行表达式、COUNT/SUM/AVG/MIN/MAX、ROUND 与 DISTINCT。每题写一条只读查询；不使用 JOIN、GROUP BY、HAVING、子查询、集合操作、WITH 或窗口函数。后续知识不属于本套要求。输出列名及列顺序必须符合题意，未要求的列不要附加；每题独立读取原始表，不依赖其他题的中间结果。

下列行列数只适用于未改动的固定输入，不能代替完整结果、列名、排序、NULL 和端点检查；**不提供完整结果或参考 SQL**。

### 1. 计划与实际的差值（AI 原创）

- **一行代表**：一次实际时长已知的学习时段。
- **输出列及顺序**：`session_id` → `learner` → `over_minutes`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：所有 actual_minutes 已知的时段都保留，包括实际为 0。over_minutes 是该行 actual_minutes 减 planned_minutes，单位分钟；可为负数、0 或正数。id 别名 session_id。
- **NULL 与零值**：actual_minutes 为 NULL 排除；pages_read 和 quality 为 NULL 不影响，不把 NULL 当 0。
- **排序与范围**：session_id 升序；不限数量。
- **固定数据下的预期形状**：14 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 2. 每次时段的完成百分比（AI 原创）

- **一行代表**：原表的一次学习时段，全部保留；不是总体平均值。
- **输出列及顺序**：`session_id` → `completion_pct`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：completion_pct 为该行实际分钟数 ÷ 计划分钟数 × 100，按实数计算并 ROUND 到 1 位小数，数值不加百分号；可超过 100。id 别名 session_id。
- **NULL 与零值**：actual_minutes 为 NULL 时仍保留该行，计算结果应为 NULL；实际为 0 输出数值 0，不补未知值。planned_minutes 均大于 0。
- **排序与范围**：session_id 升序；不限数量。
- **固定数据下的预期形状**：16 行 × 2 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 3. 每小时阅读页数（AI 原创）

- **一行代表**：一次能计算阅读速度的学习时段；不是学习者统计。
- **输出列及顺序**：`session_id` → `pages_per_hour`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：仅保留 actual_minutes 大于 0 且 pages_read 已知的记录，pages_read 为 0 也要保留。pages_per_hour = pages_read × 60 ÷ actual_minutes，实数计算，ROUND 到 2 位小数。id 别名 session_id。
- **NULL 与零值**：actual_minutes 为 NULL 或 0 均排除，避免零分母；pages_read 为 NULL 排除；quality 不影响。
- **排序与范围**：舍入后的 pages_per_hour 降序，同值 session_id 升序；不限数量，不需要按舍入前值排序。
- **固定数据下的预期形状**：12 行 × 2 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 4. 达成计划且自评合格的 SQL 时段（AI 原创）

- **一行代表**：一次学习时段；同一学习者可出现多行。
- **输出列及顺序**：`session_id` → `learner` → `actual_minutes` → `quality`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：topic 必须是 SQL，actual_minutes 至少等于该行 planned_minutes，并且 quality 至少为 4.0，均计入相等边界。id 别名 session_id。
- **NULL 与零值**：actual_minutes 或 quality 为 NULL 排除；pages_read 未知不影响。
- **排序与范围**：actual_minutes 降序，同值 session_id 升序；不限数量。
- **固定数据下的预期形状**：6 行 × 4 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 5. 实际时长或阅读量待补充（AI 原创）

- **一行代表**：一次至少缺少一项记录的学习时段；两项都缺也只出现一次。
- **输出列及顺序**：`session_id` → `actual_minutes` → `pages_read`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：actual_minutes 未知，或 pages_read 未知；满足任一条件即保留。id 别名 session_id。
- **NULL 与零值**：待补充指 NULL；0 是已知数据，不因此入选。输出保留原始 NULL。quality 未填不单独构成入选条件。
- **排序与范围**：session_id 升序；不限数量。
- **固定数据下的预期形状**：3 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 6. 时长榜第一页（AI 原创）

- **一行代表**：一条进入第一页的学习时段记录；不是一位学习者。
- **输出列及顺序**：`session_id` → `learner` → `actual_minutes`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：仅 actual_minutes 已知的时段参与；按指定顺序取前 3 条（第 1～3 位），即使末位同值也不额外扩展。id 别名 session_id。
- **NULL 与零值**：actual_minutes 为 NULL 排除；0 仍有资格参与排序；quality 和 pages_read 为 NULL 不影响。
- **排序与范围**：actual_minutes 降序，同值 session_id 升序，固定截取 3 条。
- **固定数据下的预期形状**：3 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 7. 时长榜第二页（AI 原创）

- **一行代表**：一条进入第二页的学习时段记录；独立查询，不依赖上一题结果文件。
- **输出列及顺序**：`session_id` → `learner` → `actual_minutes`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：仅 actual_minutes 已知的时段参与；重新对所有候选记录排序，跳过前 3 条后取接下来的 3 条，即第 4～6 位。id 别名 session_id。
- **NULL 与零值**：actual_minutes 为 NULL 排除；0 保留资格；quality 和 pages_read 不影响。
- **排序与范围**：actual_minutes 降序，同值 session_id 升序；固定跳过 3 条、最多取 3 条，并列不额外扩展。
- **固定数据下的预期形状**：3 行 × 3 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。

### 8. 适中时长的非 Python 时段（AI 原创）

- **一行代表**：一次学习时段。
- **输出列及顺序**：`session_id` → `topic` → `actual_minutes` → `quality`；同名原字段直接输出，改名与计算列按上述别名输出。
- **筛选与计算**：topic 不是 Python，且 actual_minutes 从 30 到 60 分钟，包含两端。id 别名 session_id；不增加自评质量门槛。
- **NULL 与零值**：actual_minutes 为 NULL 排除；quality 为 NULL 仍输出该行并原样保留；pages_read 是否未知不影响。
- **排序与范围**：actual_minutes 升序，同值 session_id 升序；不限数量。
- **固定数据下的预期形状**：6 行 × 4 列（AI 本地验证值，仅提示形状，不能代替完整结果检查）。
