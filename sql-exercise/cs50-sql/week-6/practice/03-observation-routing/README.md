# 海洋观测：路由与副本滞后

AI 原创，共 8 题。两张表是同一台 SQLite 上的固定数据快照，不是实际分片/复制部署；`hash_value` 和 `random_boat` 是给定输入，不要求实现哈希算法或随机生成新分配。用它们观察同一份记录按不同路由规则会有什么后果。

## 数据与运行

依[总说明](../README.md)运行本套 setup 和独立 self-test，各题从固定输入开始。重置只影响本套表、不动作答。

| 表 | 字段 | 含义 |
|---|---|---|
| `readings` | `id` | 主表记录身份，8 行 |
| `readings` | `observed_at` | 毫秒时间戳，唯一非空 |
| `readings` | `hour` | 时间中的小时，0～23 |
| `readings` | `hash_value` | 给定哈希，0～1499，含两端 |
| `readings` | `random_boat` | 一次既定随机分配，A/B/C |
| `readings` | `temperature_tenths` | 温度，整数，单位 0.1℃ |
| `replica_readings` | `id` | 副本中记录身份，初始 6 行 |
| `replica_readings` | `observed_at` | 已复制的时间戳 |
| `replica_readings` | `temperature_tenths` | 已复制的温度 |

小时路由规则：A 为 0～7，B 为 8～15，C 为 16～23，小时整数端点均计入。哈希路由规则：A 为 0～499，B 为 500～999，C 为 1000～1499，均含两端。

本套需要 **CASE** 表达式，它按第一个成立的分支返回值：`CASE WHEN 条件 THEN 值 WHEN 条件 THEN 值 ELSE 值 END`，可放在 SELECT 中生成路由列。这里是当前路由主题所需的有限说明，不要求过程、循环或窗口函数。

## 第 1 题：给定随机分配（SQLite）

在 [1.sql](1.sql) 按 random_boat 汇总，输出 `boat`、`reading_count`，分别为船标记及观测数量。按 boat 升序，不重新随机，不丢弃重复温度。结果反映本次固定分配，不证明未来每次随机都会完全均匀。

## 第 2 题：按小时的完整逐行路由（SQLite）

在 [2.sql](2.sql) 按给定小时规则为每条记录生成 `hour_boat`。每行仍是一条观测，列依次为 `id`、`observed_at`、`hour_boat`，按 id 升序。然后用第二条查询按该路由分组输出 `boat`、`reading_count`，按 boat 升序。只显示存在的分组，不另补 0 行。题目需要 CASE，不允许手工列出各 ID 的船。

## 第 3 题：按哈希的范围边界（SQLite）

在 [3.sql](3.sql) 用 CASE 按给定哈希规则逐行路由，列依次为 `id`、`hash_value`、`hash_boat`，按 id 升序。0、499、500、999、1000、1499 均是有意保留的边界，不得遗漏或重复路由。

## 第 4 题：同一范围会访问哪些船（SQLite）

在 [4.sql](4.sql) 写三条独立查询，分别得到 **2026-10-01 00:00:00.000（计入）至 2026-10-01 01:00:00.000（不计入）** 内的既定随机船、小时路由船、哈希路由船。每个结果仅一列 `boat`，去重、升序。根据实际输出比较需要访问的船，不能把单条观测的定位能力当作范围查询能力。

## 第 5 题：指定记录的路由（SQLite）

在 [5.sql](5.sql) 使用命名参数 `:stamp` 精确匹配 observed_at，输出 `id`、`hash_value`、`hash_boat`，按 id 升序。用 `python3 ../run-parameter.py practice.db 5.sql '{"stamp":"2026-10-01 08:00:00.000"}'` 运行，再试不存在的 `2026-10-01 09:00:00.000`，后者应为空。不可通过字符串拼接生成 SQL。

## 第 6 题：已写入但副本尚未看见（SQLite）

在 [6.sql](6.sql) 先查主表已存在而 replica_readings 没有的记录，输出 `id`、`observed_at`，按 id 升序。然后开启事务，把缺失记录复制到 replica_readings（不覆盖已有行），再执行同一查询观察差异，最后回滚，并再次查询确认恢复。这里用两张表模拟副本滞后，不表示开事务就能配置真实复制，也不声称完成了多服务器一致性测试。

## 第 7 题：范围参数化（MySQL）

独立 MySQL 库导入 `setup-mysql.sql`。在 [7.sql](7.sql) 创建预处理语句 `range_read`，按起止两个参数匹配 observed_at，起点计入、终点不计入；输出 `id`、`observed_at`、`temperature_tenths`，按 observed_at、id 升序。先测试与第 4 题相同的范围，再测试 2026-10-01 `08:00:00.000`（计入）至 `16:00:00.000`（不计入）；每次以用户变量绑定，而不是拼接。最后释放预处理语句。

验证边界仅由参数决定，毫秒不被截断；不要把 SQL 关键词作为范围字符串拼进去，更不要以 SQLite 的 `.parameter` 运行成功代替 MySQL PREPARE。

## 第 8 题：时间范围与查询计划（PostgreSQL）

独立 PostgreSQL 库导入 `setup-postgresql.sql`。在 [8.sql](8.sql) 创建索引 `ix_readings_time_id`，键顺序为 observed_at、id；用 PostgreSQL `EXPLAIN` 查看第 4 题的时间范围查询，再实际执行，输出列与第 7 题相同，排序也相同。`EXPLAIN` 是 PostgreSQL 的计划命令，不写成 SQLite 的 EXPLAIN QUERY PLAN。

随后用一个可回滚事务插入 ID=9、时间 `2026-10-02 00:00:00.000`、hash_value=10、temperature_tenths=133，再查询 **2026-10-01 00:00:00.000（计入）至 2026-10-02 00:00:00.000（不计入）**，确认次日端点不混入；最后回滚。小数据允许顺序扫描，不强求计划选择索引。

## 输入自测与检查

self-test 只验证 readings=8、replica_readings=6、结构与数据边界，成功输出 `input_check=ok`。第 2、4、6 题有多个结果集，逐个检查；自检不预填各船路由、目标查询或最终结论。

参考 [Week 6](https://cs50.harvard.edu/sql/notes/6/)、[MySQL 预处理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-prepared-statements.html)、[PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html)。官方 Deep 的情境和本套原创数据不同，不把这些路由结果当官方答案。
