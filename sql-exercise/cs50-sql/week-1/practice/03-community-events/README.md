# 社区活动：筛选与统计

本套为 **AI 原创中文练习**，共 8 题；情境、固定数据和题目均为原创，不是官方 Psets 翻译。活动是否举办、报名者是否到场、到场者是否评分是三个不同事实。按活动或按参与者统计时，应先明确哪些活动和报名记录进入统计。

## 建库与运行

每套题组使用各自目录内的独立 `practice.db`，不要共用其他套或官方 Psets 的数据库。先在仓库根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/practice/03-community-events
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
```

`setup.sql` 是已给定的建表和插入数据脚手架，不要求学习者设计表或先学写入语句。**再次运行会删除并重建本题组同名表、重置固定数据；不会改动任何 `.sql` 作答文件。** 请只在本题组独立练习库运行。

先阅读下方结构及逐题要求，再在对应编号文件的空白处作答。每题通常一条查询；01-library 第 1 题与 02-course-enrollment 第 1 题分别要求两条独立对照查询，其余题一条即可。当前套的例外以逐题正文为准。

运行已写好的答案，例如第 1 题（两条对照时会连续显示两个结果）：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

查看输入表结构可以运行：

```sh
sqlite3 -bail practice.db '.schema'
```

使用交互终端时，每个新连接先执行 `PRAGMA foreign_keys = ON;`。上方 setup/self-test 已各自启用外键。无需 check50 或 submit50。

## 数据字典与关系

一个 venue 有零到多场 events；每场 event 归属一个场地。participants 与 events 通过 registrations 多对多关联。到场状态保留在报名记录中，活动状态另记，两个 status 不能互相替代；所有外键不可空。

不同表的同名字段需按所属表区分，以数字 ID 表示对象身份；查询输出可以包含重名行，不能仅因显示名称相同便合并对象。未指定的额外条件不要自行添加。表中未专门说明可空的列均不可空（主键 ID 作为身份不得缺失）；主键及外键已由脚手架给定。

### `venues`

`id`：场地身份；`name`：场地名；`capacity`：可容纳人数，NULL 表示未记录。

固定规模：4 行、3 列。

### `events`

`id`：活动身份；`venue_id`：所在场地；`title`：名称可重复；`event_date`：YYYY-MM-DD 日期；`status` 为 `held`（实际举办）或 `cancelled`（取消）。

固定规模：8 行、5 列。

### `participants`

`id`：参与者身份；`name`：显示姓名，允许重名。

固定规模：6 行、2 列。

### `registrations`

`event_id`、`participant_id` 合起来唯一；`status` 为 `attended`（到场）、`no_show`（未到）、`cancelled`（取消报名）；`rating` 是 1～5 分，NULL 表示未评分。活动取消后可能仍保留先前到场状态，须以题目要求同时判断活动状态。

固定规模：14 行、4 列。

## 作答要求

本题组每题一条查询。下列每题已说明一行的含义、输出列及顺序、边界与排序；无需使用 CTE、窗口函数、视图或 ORM。

### 第 1 题：当月已举办活动的明细

列出 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的活动。每行代表一场活动，即使没有报名也保留；不同 ID 的同名活动分开。列依次为 events.id AS event_id、title、venues.name AS venue_name、event_date。capacity 为 NULL 不排除活动。先按 event_date 升序，再按 event_id 升序，无数量上限。

作答文件：[1.sql](1.sql)。

### 第 2 题：零到场活动也进入汇总

对 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的每场活动，统计 registrations.status = 'attended' 的人数和这些到场者的平均评分。每行代表一场活动；零到场也保留。列依次为 events.id AS event_id、title、到场数 AS attendee_count、平均分 AS average_rating（四舍五入 2 位小数）。NULL rating 不计入平均分，但仍计到场；无已知评分时平均分为 NULL，零到场计数为 0。先按 attendee_count 降序，再按 event_id 升序，无数量上限。

作答文件：[2.sql](2.sql)。

### 第 3 题：到场数达到门槛

在 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的活动中，找出到场人数至少为 3 的活动；到场指 registrations.status = 'attended'，不是总报名数。每行代表一场活动，列依次为 events.id AS event_id、title、到场人数 AS attendee_count。NULL rating 的到场记录照计。先按 attendee_count 降序，再按 event_id 升序，无数量上限。

作答文件：[3.sql](3.sql)。

### 第 4 题：重复参与者

找出到场过至少 2 场不同活动的参与者；只计 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 且 registrations.status = 'attended' 的记录。每行代表一个 participant_id，同名不能合并。列依次为 participants.id AS participant_id、name AS participant_name、到场活动数 AS attended_event_count。rating 是否 NULL 不影响计数。按 participant_id 升序，无数量上限。

作答文件：[4.sql](4.sql)。

### 第 5 题：全部场地的当月活动数

对所有场地统计 event_date 从 2026-05-01 至 2026-05-31（包含两端）且 events.status = 'held' 的不同活动数。每行代表一个 venue_id；没有活动或没有符合条件活动的场地都保留且计 0；capacity 为 NULL 不排除。列依次为 venues.id AS venue_id、name AS venue_name、活动数 AS event_count。报名人数不改变活动数。先按 event_count 降序，再按 venue_id 升序，无数量上限。

作答文件：[5.sql](5.sql)。

### 第 6 题：有到场但没有缺席记录

只在 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的活动内比较：找出至少一条 registrations.status = 'attended'，且没有任何 status = 'no_show' 记录的参与者。status = 'cancelled' 不算缺席；区间外及已取消活动中的记录均不参与比较。每行代表一个 participant_id，列依次为 participants.id AS participant_id、name AS participant_name；rating 为 NULL 不影响判断。按 participant_id 升序，无数量上限。

作答文件：[6.sql](6.sql)。

### 第 7 题：有到场者未评分的活动

找出至少一位到场者 rating 为 NULL 的活动；仍限定 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held'、registrations.status = 'attended'。每行代表一场活动，多位未评分仍只出现一次；零到场不能当成有一位未评分到场者。列依次为 events.id AS event_id、title。按 event_id 升序，无数量上限。

作答文件：[7.sql](7.sql)。

### 第 8 题：到场最多的所有参与者

在 event_date 从 2026-05-01 至 2026-05-31（包含两端）、events.status = 'held' 的活动内，按 registrations.status = 'attended' 统计每人的不同到场活动数，找出到场数达到全体最大值的所有参与者，保留全部并列。每行代表一个 participant_id，不能按姓名合并。列依次为 participants.id AS participant_id、name AS participant_name、到场数 AS attended_event_count。NULL rating 照计到场；零到场者仅在最大值也为 0 时才可能入选。按 participant_id 升序，无数量上限。

作答文件：[8.sql](8.sql)。

## 输入自测与结果规模

`self-test.sql` 可独立运行且可重复运行，不依赖先运行其他检查脚本。**它不能判题**：只验证输入库结构、固定行数、空值数量、数据库与外键完整性，不读取 `1.sql`～`8.sql`，也不包含题目答案查询。成功时首个结果为 `ok|25`（`input_check|passed_checks`），随后逐表输出 `table_name|expected_columns|expected_rows|actual_rows`。失败会触发约束错误或 SQL 错误；`-bail` 让命令立即停止，应先核对当前路径、练习库和 setup。

| 表 | expected_columns | expected_rows | actual_rows（完整输入库） |
|---|---:|---:|---:|
| `venues` | 3 | 4 | 4 |
| `events` | 5 | 8 | 8 |
| `participants` | 2 | 6 | 6 |
| `registrations` | 4 | 14 | 14 |

以下仅为固定数据上经本地验证的预计结果规模，不是答案；同样行列数不能证明正确。完整结果、列名、重复次数和必要排序仍需检查。两条对照查询分别列出规模。

| 题号 | 预计行数 | 预计列数 |
|---|---:|---:|
| 1 | 4 | 4 |
| 2 | 4 | 4 |
| 3 | 1 | 3 |
| 4 | 3 | 3 |
| 5 | 4 | 3 |
| 6 | 3 | 2 |
| 7 | 2 | 2 |
| 8 | 3 | 3 |

## 检查与继续练习

可以每天只写少量题，也可以按题号请求检查。当前套按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套；可选优化建议不阻止通过。检查意见直接在对话反馈，AI 不覆盖你的作答、不生成 review.md。需要帮助时先给思路与提示，不提前解答。

## 知识范围与来源

知识对齐 [CS50 SQL Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/) 的关系、子查询、JOIN、集合与分组，并衔接 Week 0 的筛选、聚合与排序。官方课程归 CS50 / Harvard University；本题组未复制官方题目或数据。建表、插入固定数据及自测断言仅是运行脚手架。
