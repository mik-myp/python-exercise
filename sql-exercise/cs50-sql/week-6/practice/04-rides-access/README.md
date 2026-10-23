# 行程分析：最小访问范围

AI 原创，共 8 题。前三个事实必须分清：删除输出列、限制账号权限、限制用户可看哪些行。SQLite 前 6 题只能验证查询与业务语义；服务端后 2 题才验证账号的实际拒绝。姓名不是可靠身份，两名 `Lin` 的 rider_id 不同。

## 数据与运行

按[总说明](../README.md)运行本套 setup、自检和作答。重置只删除重建本套对象，保留编号答案。写入题从新副本开始，别在官方数据库执行。

| 表 | 字段 | 含义 |
|---|---|---|
| `rides` | `id` | 行程身份，6 行 |
| `rides` | `rider_id` | 乘客身份，同一人可多程 |
| `rides` | `rider_name` | 显示姓名，可重名 |
| `rides` | `origin` | 起点，英文值 |
| `rides` | `destination` | 终点，英文值 |
| `rides` | `fare_cents` | 非负整数分 |
| `audit_events` | `id` | 日志身份，初始 1 行 |
| `audit_events` | `actor` | 操作人标签 |
| `audit_events` | `action` | 操作内容 |

## 第 1 题：分析视图的列（SQLite）

在 [1.sql](1.sql) 创建 `analysis` 视图，仅按顺序输出 `id`、`origin`、`destination`、`fare_cents`，不含 rider_id/rider_name；再按 id 升序查询视图全部行。保留所有行与金额，不把移除姓名误称为不可重新识别的匿名化。

## 第 2 题：路线汇总（SQLite）

在 [2.sql](2.sql) 按 origin、destination 组合分组，列依次为 `origin`、`destination`、`ride_count`、`total_cents`；按总金额降序，再起点、终点升序。相反方向是不同路线，不因同乘客或同金额去重。

## 第 3 题：精确目的地参数（SQLite）

在 [3.sql](3.sql) 写 `:destination` 参数化查询，只返回匹配行，列依次为 `id`、`origin`、`destination`、`fare_cents`，按 id 升序。先用 `Airport`，再用 `Airport' OR 1=1 --`。通过 `python3 ../run-parameter.py practice.db 3.sql '{"destination":"Airport"}'` 执行，不用 f-string 拼 SQL；恶意样式的完整值没有匹配，应为空。

## 第 4 题：知道行程号仍需限制身份（SQLite）

在 [4.sql](4.sql) 写单条查询，同时接受 `:ride_id` 与 `:rider_id`，只在行程确实属于该乘客时返回一行，列为 `id`、`origin`、`destination`、`fare_cents`，按 id 升序。分别试 `(1,10)`、`(1,11)` 和不存在的 `(999,10)`；后两者为空。只比较 rider_name='Lin' 不满足要求。这个 SQL 是业务范围条件，参数化自身不会自动添加它。

## 第 5 题：事件日志只把输入当值（SQLite）

在 [5.sql](5.sql) 的事务里插入 ID=2、actor=`analyst`、action=`requested 'Airport'` 的一条日志，正确保存单引号；查询该行的 `id`、`actor`、`action`，再回滚。然后查询日志行数 AS `event_count`。这里是固定文字的 SQL 引号练习；动态输入应绑定参数，不能只凭手工转义宣称所有输入安全。

## 第 6 题：相同费用不合并行程（SQLite）

在 [6.sql](6.sql) 写查询，找出从 `Campus` 到 `Airport`、费用等于这一路线最高费用的所有行程。列依次为 `id`、`rider_id`、`fare_cents`，按 id 升序，保留全部并列，不以姓名分组、DISTINCT 金额或 LIMIT 1 丢掉行程。

## 第 7 题：MySQL 最小授权与收回（MySQL）

仅在**自己控制的隔离 MySQL 服务**、专用练习数据库执行。先导入 `setup-mysql.sql`；管理员有创建新测试账号的权限，另开普通测试用户连接。于 [7.sql](7.sql) 写分段操作并标明由哪个连接执行：

1. 创建与第 1 题相同四列的 `analysis` 视图，使用定义者权限；创建新的专用测试账户 `w6_ride_reader`（明确匹配自己的连接 host，自己设置测试密码），不得使用已有业务账户。
2. 仅授予该账户当前练习库 `analysis` 的 SELECT，不授予 rides 基础表权限。
3. 普通连接读 analysis 成功，列与行数符合固定输入；读 rides、更新 rides 均预期拒绝。记录实际错误，不能以管理员连接代替权限测试。
4. 管理员收回视图 SELECT 后，普通连接再读视图应拒绝。最后只清理自己创建的账户和对象，按实际环境记录结果。

MySQL 账号由 user 与 host 共同标识，授权和回收须针对同一个账号。本题没有统一可公开复用的密码；没隔离服务或创建用户权限时记录“未执行”即可，不能更改共用服务配置强行验证。方言作答保留空白。

## 第 8 题：PostgreSQL 对象权限链（PostgreSQL）

独立 PostgreSQL 学习库导入 `setup-postgresql.sql`。在 [8.sql](8.sql) 写管理员/普通角色的操作分段：创建同样的 `analysis` 四列视图，以及**新建**无登录权限的测试角色 `w6_ride_reader`。用 `SET ROLE` 模拟该角色前，需管理员有设置角色的资格；没有则停止此题实测，不扩大已有权限。

只授予连接当前库所需 CONNECT、所在 schema 的 USAGE、analysis 的 SELECT；不授予 rides SELECT 或 UPDATE。默认定义者语义的普通视图由有权访问基础表的创建者创建，不使用 security_invoker。用 SET ROLE 后读 analysis 成功、读基础表和写入基础表拒绝，再 RESET ROLE。管理员 REVOKE 视图 SELECT 后再次 SET ROLE 测试拒绝；最终清理本题新建角色及其授权。

`GRANT USAGE ON SCHEMA ...` 控制使用命名空间，不能替代表 SELECT。PostgreSQL 的 `SET ROLE`、schema/表权限与 MySQL 用户语法不同，不用 MySQL 的引号或 `database.table` 授权语法硬套。所有测试只在独立库；角色是服务器范围的对象，只创建并删除本题专用新角色。

## 输入自测与检查

新库 self-test 输出 `input_check=ok`、rides=6、audit_events=1；不预创建视图、账号或题目 SQL。第 7、8 题的拒绝是预期验收，必须和正常查询成功分开观察；没有实测拒绝时不可写“权限已隔离”。

求助先提示，检查在对话反馈。参考 [Week 6](https://cs50.harvard.edu/sql/notes/6/)、[MySQL GRANT](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/grant.html)、[PostgreSQL GRANT](https://www.postgresql.org/docs/current/sql-grant.html)。
