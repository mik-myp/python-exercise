# 交通卡：精度与类型迁移

AI 原创，共 8 题。SQLite 题使用整数分保存余额变化，MySQL/PostgreSQL 题自行设计相同概念的服务器表；不能把 SQLite 的 `NUMERIC` 声明当作固定精度证明。

## 数据与运行

在本目录按[总说明](../README.md)运行 `setup.sql`、`self-test.sql`，再填写空白 `1.sql`～`8.sql`。setup 会重置本套表和目标视图，不修改作答；各题默认从新副本开始。金额正数表示充值、负数表示扣费，初始余额均为零；不得删除扣费行。时间字符串都为本地业务时间，不做时区换算。

| 表 | 字段 | 含义 |
|---|---|---|
| `cards` | `id` | 卡身份，4 行 |
| `cards` | `label` | 唯一卡标签 |
| `stations` | `id` | 站身份，3 行 |
| `stations` | `name` | 唯一站名 |
| `stations` | `line` | `red` 或 `blue` |
| `swipes` | `id` | 事件身份，10 行 |
| `swipes` | `card_id` | 非空卡外键 |
| `swipes` | `station_id` | 可空车站外键；充值无车站 |
| `swipes` | `kind` | `enter`、`exit`、`deposit` |
| `swipes` | `occurred_at` | `YYYY-MM-DD HH:MM:SS` |
| `swipes` | `amount_cents` | 非零整数分 |

## 第 1 题：每张卡的余额（SQLite）

在 [1.sql](1.sql) 查询全部卡，一行一张卡。列顺序为 `card_id`、`label`、`balance_cents`，最后一列为全时段金额之和；无事件的卡也保留、金额为 0。按 `card_id` 升序，无数量限制，不把事件条数当余额。

## 第 2 题：当月事件分布（SQLite）

在 [2.sql](2.sql) 查询从 **2026-10-01 00:00:00（计入）至 2026-11-01 00:00:00（不计入）** 的事件，按 `kind` 分组。列依次为 `kind`、`event_count`、`net_cents`，分别为类型、事件数、该类型金额合计，按 `kind` 升序；只显示存在的类型，不按车站或卡再次拆分。

## 第 3 题：余额为负的卡（SQLite）

在 [3.sql](3.sql) 只输出全时段余额严格小于零的卡，列依次为 `card_id`、`label`、`balance_cents`。按余额升序、同值再按卡 ID 升序；不要先把充值或扣费行筛走，零余额不出现。

## 第 4 题：事件公开投影（SQLite）

在 [4.sql](4.sql) 创建 `public_swipes` 视图，只含 `id`、`station_id`、`kind`、`occurred_at`、`amount_cents`，顺序固定，不输出 `card_id` 或卡标签。之后写一条查询按 `id` 升序读取所有视图行。保留 station_id 为 NULL 的充值，不能通过内连接丢弃。这是列投影练习，不声称 SQLite 能强制隔离基础表访问，也不声称去掉卡号即可彻底匿名。

## 第 5 题：零净变化仍然是两条事件（SQLite）

在 [5.sql](5.sql) 开启事务，为卡 4 加两条事件：ID 11 为 `deposit`、车站 NULL、金额 +500；ID 12 为 `enter`、车站 1、金额 -500，时间均为 `2026-10-05 12:00:00`。查询卡 4 的 `event_count`、`net_cents`（无事件也输出一行且净额为 0），然后回滚，再查询相同两列。结果中一行代表对卡 4 的整体统计；回滚后输入完全恢复，不提交。

## 第 6 题：范围索引与语义（SQLite）

在 [6.sql](6.sql) 创建复合索引 `ix_swipes_card_time`，列顺序为 `card_id`、`occurred_at`；用 `EXPLAIN QUERY PLAN` 查看卡 1 在第 2 题同一时间范围的查询，再执行查询。只输出 `id`、`occurred_at`、`amount_cents`，按时间升序、ID 升序。索引不能改变日期边界或结果；小数据不要求一定走索引，不以耗时证明答案正确。

## 第 7 题：MySQL 精确金额表（MySQL）

需独立 MySQL 数据库；先导入 `setup-mysql.sql`，它只提供 cards/stations。于 [7.sql](7.sql) 创建 `server_swipes`：自增整数 `id` 主键、非空 `card_id` 外键、可空 `station_id` 外键、非空 `kind` 枚举、非空 `occurred_at` 日期时间（含毫秒，默认当前时间）、非空 `amount` 为 `DECIMAL(7,2)` 且不等于零。类型允许 enter/exit/deposit，金额单位元，允许正负，不额外强制类型与符号对应。

自行写可恢复探针：+5.00 与 -2.40 允许；0、无效 `kind='ride'`、不存在卡 ID 拒绝；两条有效记录的 amount 相加应精确等于 2.60。保留明确自增身份，不用浮点。作答中的 DDL 在专用库，数据探针结束回滚；MySQL 建表不能靠回滚撤销。

## 第 8 题：PostgreSQL 命名枚举与金额（PostgreSQL）

先导入 `setup-postgresql.sql`。于 [8.sql](8.sql) 创建命名枚举 `swipe_kind`（同样三个英文值）与 `server_swipes`，字段顺序和第 7 题一致：`id` 用 SERIAL 主键、外键类型与给定整数主键兼容、`kind` 使用命名枚举、`occurred_at` 为 TIMESTAMP(3) 默认当前时间、`amount` 为 NUMERIC(7,2) 且非空非零。其余可空规则同第 7 题。

分别验证 +5.00/-2.40 的精确合计、毫秒保留、零金额和无效枚举被拒绝，再回滚数据探针。不要使用 PostgreSQL 不存在的 UNSIGNED。不能用第 7 题的 MySQL 执行结果替代验证。

## 输入自测与检查

`self-test.sql` 在未作答的新库中输出 `input_check=ok`，并显示 3 张表的规模（cards 4、stations 3、swipes 10）；自检不创建题目要求的视图、索引或服务器结构，也不判题。前 6 题 SQLite 查询和事务、后 2 题对应方言的实际验证结果见交付报告，不能仅凭期望描述声称本机已有可用服务认证。

求助先给提示，作答后按题号请求检查。来源范围：[Week 6](https://cs50.harvard.edu/sql/notes/6/)、[MySQL DECIMAL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/fixed-point-types.html)、[PostgreSQL 数值类型](https://www.postgresql.org/docs/current/datatype-numeric.html)。
