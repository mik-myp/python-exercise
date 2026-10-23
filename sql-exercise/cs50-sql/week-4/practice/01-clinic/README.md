# 门诊：不同读者需要不同视图

本套 8 题为 AI 原创。目标是分清预约明细、隐私投影、时间子集与按日汇总；同名患者仍是不同的人。

## 建库与使用

在本目录执行：

```sh
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
sqlite3 practice.db
```

进入交互终端，执行 `PRAGMA foreign_keys = ON;`，设置 `.headers on`、`.mode column`，再按顺序 `.read 1.sql` 至 `.read 8.sql`。建库会重置本套同名对象，只用于独立练习库；重复建库不会改变作答文件。共用流程见[上级说明](../README.md)。

第 7 题修改输入，第 8 题恢复这条输入并改变视图定义。中途不要重置；整套重测前退出连接、运行 setup，再顺序读入答案。

## 数据字典

| 表 | 字段 | 含义与边界 |
|---|---|---|
| `patients` | `id` | 患者主键，5 人 |
| `patients` | `name` | 非空显示名，可重名 |
| `patients` | `phone` | 联系电话，可空 |
| `clinicians` | `id` | 医生主键，3 人 |
| `clinicians` | `name` | 非空姓名 |
| `clinicians` | `specialty` | 非空专科代码 |
| `visits` | `id` | 预约主键，共 8 行 |
| `visits` | `patient_id` | 非空患者外键，一名患者可多次预约 |
| `visits` | `clinician_id` | 非空医生外键，一名医生可多次预约 |
| `visits` | `visited_on` | 非空 ISO 日期，无时间部分 |
| `visits` | `fee_cents` | 非空非负整数，单位为分；允许零费用 |
| `visits` | `status` | 非空：`booked`、`done`、`cancelled` |

未列默认值的字段没有默认值。除 `phone` 外均不可空；不能把缺电话当作匿名化条件。每条 `visits` 是一次预约，不是一次付款，以下收入是本题约定的完成预约费用口径，不是现金到账。

## 作答要求

每题写入同号 `.sql`。建视图题只定义，不附加未经要求的输出；观察题使用下面规定的列和顺序。除第 7、8 题指定变更外，不修改基础表数据。视图定义不强制行顺序，要求排序的读取语句显式排序。

### 第 1 题：面向公开分析的明细

创建普通视图 `public_visits`，直接读取 `visits`，保留全部预约。列依次为 `id`、`patient_id`、`clinician_id`、`visited_on`、`fee_cents`、`status`；不含姓名、电话，每行仍是一次预约，不去重患者。

本题只是少暴露列，不能把保留患者编号的接口当成已经充分匿名化，更不能据此限制 SQLite 文件持有者。固定输入视图为 8 行、6 列。

### 第 2 题：院内关联明细

创建普通视图 `visit_details`，连接患者、医生与预约。全部预约均保留，每行一次预约。列依次为 `visit_id`、`patient_id`、`patient_name`、`clinician_id`、`clinician_name`、`visited_on`、`fee_cents`、`status`；两个人名列分别来自患者与医生。

不能按重名患者合并，也不输出电话。固定输入 8 行、8 列。它与第 1 题均须直接依赖原表，不相互依赖。

### 第 3 题：十月完成记录

创建普通视图 `october_done`，直接读取 `visits`，只保留 `status = 'done'` 且日期在 **2026-10-01 至 2026-10-31，两端计入**的预约。

列依次为 `visit_id`（原 `id`）、`patient_id`、`clinician_id`、`visited_on`、`fee_cents`。固定输入 3 行、5 列；9 月 30 日和 11 月 1 日不属于范围，取消或仅预约均不属于完成。

### 第 4 题：每天的完成费用

创建普通视图 `daily_revenue`，必须读取第 3 题 `october_done`。每行一个有完成记录的日期，输出 `visited_on`、`done_count`（预约条数）、`revenue_cents`（费用总和）。无记录日期不补零，不按患者去重。

固定输入 2 行、3 列。不连接患者或医生明细，避免无关地改变统计单位。

### 第 5 题：收入达到门槛的日期

只写一条查询，读取 `daily_revenue`，找 `revenue_cents` 至少为 15,000 分的日期（计入边界）。输出 `visited_on`、`done_count`、`revenue_cents`，按收入降序，同值按日期升序，无数量限制。固定输入 1 行、3 列。

### 第 6 题：包括零完成的医生

创建普通视图 `clinician_totals`，直接读取原表。每位医生一行，统计**所有日期**中 `done` 预约，不因医生没有完成预约就消失。

输出 `clinician_id`、`clinician_name`、`done_count`、`revenue_cents`。无完成预约时 `done_count` 为 0，`revenue_cents` 保留聚合得到的 NULL；这里明确不要求把 NULL 变为 0。零费用的已完成预约计入次数。固定输入 3 行、4 列。

### 第 7 题：底表变更是否自动反映

本题写一条更新和一条读取。仅把预约 `id = 8` 的 `status` 改成 `'done'`，其他字段不动；然后从 `october_done` 统计条数，只输出一列 `visit_count`。

不重新创建任何视图，观察第 3、4 题定义是否自动反映修改。读取为 1 行、1 列；完成预约条数应从题 3 的 3 条增加到 4 条。这是本题的观察目标，不是重新读取答案文件。

### 第 8 题：恢复输入并重新定义接口

先仅把预约 `id = 8` 状态恢复为 `'booked'`。删除旧 `public_visits` 定义，再创建同名普通视图，新定义仅输出 `id`、`visited_on`、常量 `'Hidden' AS patient_name`，保留全部预约。

最后查询新视图的这三列，按 `id` 升序；输出 8 行、3 列。原始患者姓名和预约数量都不改变，其他视图仍可查询。恢复后可重新运行输入自测；重新定义接口不等于删除底表。

## 输入自测与检查

`self-test.sql` 是输入环境自检，刚建库时应返回 `ok|12`，并列出三表行数；它不读取答案，不检测目标视图、不判题。第 7 题后输入已经变化，应在第 8 题恢复后或重建后再测。

预计形状是固定数据本地验证值，不能替代完整内容、列名、范围端点与重复检查。无额外可选题，按“检查 → 自行修改 → 再检查”推进，不因可选优化阻止通过。
