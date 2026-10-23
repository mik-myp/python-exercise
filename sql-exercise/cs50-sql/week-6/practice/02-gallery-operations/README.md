# 美术馆：软删除与重复操作

AI 原创，共 8 题。`deleted` 是业务状态，不物理删行；同名作品仍按 ID 区分。关注把几条 SQL 包在一起后，重复调用、部分失败、事务与日志会发生什么。

## 数据与运行

运行 `setup.sql` 和 `self-test.sql`，方法见[总说明](../README.md)。会重置本套表与视图，不改作答。各题独立从固定输入开始，只有题内明确要求的两次操作共享状态。

| 表 | 字段 | 含义 |
|---|---|---|
| `works` | `id` | 作品身份，5 行 |
| `works` | `title` | 标题可重名，两个 River 不是同一件 |
| `works` | `acquired` | 获藏日期 YYYY-MM-DD，可空 |
| `works` | `deleted` | 0 在藏、1 软删除，非空 |
| `sale_log` | `id` | 日志主键，初始 1 行 |
| `sale_log` | `work_id` | 非空唯一外键，一件作品最多一条售出日志 |
| `sale_log` | `action` | 固定为 `sold` |

这是指定的简单模型：不支持出售后重新买入，故唯一 `work_id` 是本题合理约束，不是所有画廊业务的通用设计。

## 第 1 题：当前作品视图（SQLite）

在 [1.sql](1.sql) 创建 `current_works` 视图，列依次为 `id`、`title`、`acquired`，仅包含 deleted=0。查询全部视图行按 id 升序；保留 acquired 为 NULL 的在藏作品，不能用“有获藏日期”代替在藏条件。

## 第 2 题：真实身份与标题（SQLite）

在 [2.sql](2.sql) 按 `deleted` 分组，列顺序为 `deleted`、`work_count`、`dated_count`、`title_count`：分别是作品数、有日期的作品数、不同标题数。按 deleted 升序。三种计数要体现各自对象，不能因为标题相同就合并两件作品。

## 第 3 题：可恢复的一次售出（SQLite）

在 [3.sql](3.sql) 开启事务，把 ID=2 的作品软删除，并写入该作品唯一一条 `sold` 日志。查询列 `work_id`、`deleted`、`log_count`，一行表示该作品的状态及日志数量；查询后回滚，再查询相同三列，确认输入恢复。不能删除作品本身、不能修改同名其他作品。

## 第 4 题：重复操作的状态条件（SQLite）

在 [4.sql](4.sql) 的一个事务中，连续尝试两次“售出 ID=1”，要求第一次成功，第二次不额外增加日志且不报唯一键错误。每次操作后各查询 `work_id`、`deleted`、`log_count`，最后回滚。设计 SQL 使不存在、已删除的对象不产生新日志；不能靠捕获唯一键错误当作正常完成。只要求单连接顺序执行的幂等性，不宣称已解决多写入者竞争。

## 第 5 题：固定日期范围（SQLite）

在 [5.sql](5.sql) 查找 deleted=0，acquired 从 **2020-01-01 至 2021-12-31（包含两端）** 的作品。列依次为 `id`、`title`、`acquired`；按 acquired、id 升序。日期 NULL 不入选，不把 2022-01-01 纳入，也不把查询写成仅 2020 或 2021 两个离散日期。

## 第 6 题：标题是参数值（SQLite）

在 [6.sql](6.sql) 写单条参数化查询，`:title` 表示完整标题，精确等号匹配，只取 deleted=0，列为 `id`、`title`，按 id 升序。通过 `python3 ../run-parameter.py practice.db 6.sql '{"title":"River"}'` 运行，再把值改为 `River' OR 1=1 --`：后者是一个完整标题值，不是额外条件。说明两次结果是否符合固定输入，不手动给字符串补引号。

## 第 7 题：带参数过程（MySQL）

在独立 MySQL 库导入 `setup-mysql.sql`。于 [7.sql](7.sql) 定义 `retire_work(IN target_id INT)`：只对存在且 deleted=0 的作品执行软删除，并新增一条 sold 日志；已删除或不存在时不写入、不报错。事务由调用者管理，过程不要隐式提交，需能被外层事务回滚；用 mysql 客户端 `DELIMITER` 正确声明过程。

自行测试 `CALL retire_work(1)` 两次、`CALL retire_work(3)`、`CALL retire_work(999)`。在外层事务中查询作品状态及日志，确认 ID=1 只有一条新增日志、ID=3 的既有日志不变、没有 999 日志；最后回滚并确认固定输入恢复。只验证顺序单连接，不承诺生产并发安全。

## 第 8 题：文本日期迁移（PostgreSQL）

导入 `setup-postgresql.sql` 后，在 [8.sql](8.sql) 将 `legacy_works.acquired` 从 TEXT 改成 DATE，保留现有全部值及 NULL。本题就近语法说明：PostgreSQL 修改类型可用 `ALTER TABLE … ALTER COLUMN … TYPE … USING …`；`USING` 明确旧值如何转型，`column::DATE` 是转换为日期的表达式。完整语句由你编写，不用 SQLite 的改表语法替代。

之后建立 `dated_works` 视图，列为 `id`、`title`、`acquired`，筛选与第 5 题相同，查询按日期、id 升序。用 psql `\d legacy_works` 确认实际列类型已为 date，而非仅改视图显示。本题不需处理非法日期；固定输入全部为有效 ISO 日期或 NULL。

## 输入自测与检查

新库输入自检应为 `input_check=ok`，works=5、sale_log=1；它不创建目标视图，不售出作品，不代替逐题检查。查询结果、日志数量、事务后恢复和参数边界都要验证，不能仅凭执行无报错认定正确。

作答保留空白；求助先提示，检查在对话反馈。知识范围对齐 [Week 6](https://cs50.harvard.edu/sql/notes/6/)、[PostgreSQL ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html)与前周写入/事务/视图。
