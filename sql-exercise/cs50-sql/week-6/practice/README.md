# Week 6 · 原创持续练习

以下为 **AI 原创中文练习**，首批 4 套，每套 8 题，共 32 题。每套前 6 题用 SQLite 巩固概念，后 2 题分别标明 MySQL/PostgreSQL 方言与服务前提；不将 SQLite 的执行结果冒充服务器方言验证。情境、固定数据与问题均原创，不替代官方 Psets，也不预填答案。

| 顺序 | 题组 | 主要目标 |
|---|---|---|
| 01 | [交通卡：精度与类型迁移](01-transit-types/README.md) | 整数分、事件与余额、事务、索引、ENUM/NUMERIC |
| 02 | [美术馆：软删除与重复操作](02-gallery-operations/README.md) | 视图、可恢复写入、幂等性、参数、存储过程和日期迁移 |
| 03 | [海洋观测：路由与副本滞后](03-observation-routing/README.md) | 固定分配、热点、范围与点查询、复制差异、服务端索引与预处理 |
| 04 | [行程分析：最小访问范围](04-rides-access/README.md) | 隐私投影、参数化与身份范围、事务、两种服务器权限 |

按官方作业之后逐套推进；可以每天分题完成，当前套按“检查 → 学习者修改 → 再检查”循环，必做内容无正确性问题后再下一套。可选优化不阻止通过，AI 不覆盖作答，不创建 review.md。首批不是总题量上限，资料准备不表示已经掌握。

## SQLite 固定数据与空白作答

每套含 `setup.sql`、`self-test.sql`、空白 `1.sql`～`8.sql`；第 7、8 题文件不能交给 sqlite3 执行。字段与要求逐题在各自 README；`setup-mysql.sql`、`setup-postgresql.sql` 仅提供对应服务端题所需起点，不实现题目目标。

进入具体题组目录运行：

```sh
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
sqlite3 -bail -header -column practice.db < 1.sql
```

**setup 会删除重建本套指定表、视图、索引并恢复固定数据，不修改任何作答文件。** 不在官方或其他题组库上执行。每套的写入题默认从自己的新副本开始，除题目明确要求的重复调用与先后步骤外，不承接其他题的修改。

`self-test.sql` 独立、可重复运行，只检查输入库的结构、固定数据与完整性，**不是判题器**，不读取编号作答，也不包含目标视图、过程或查询答案。完成写入题后输入库可能有意变化，应重置后再运行输入自检。

## 参数题的运行工具

[run-parameter.py](run-parameter.py)只读取一份**单条查询**作答并绑定 JSON 参数，不补写 SQL、不判断正确性。需要 Python 3，使用标准库。例：

```sh
python3 ../run-parameter.py practice.db 6.sql '{"title":"River"}'
```

参数名以具体题目为准。保留 `:title` 等占位符；不要把 JSON 字符串或 f-string 拼进 SQL。此工具以只读连接运行，不可用来执行事务写入题。

## MySQL 与 PostgreSQL 题

使用有权创建测试对象的独立学习数据库。先自行连接已有授权服务，再在当前题组目录导入对应 `setup-mysql.sql` 或 `setup-postgresql.sql`。脚手架不自动创建数据库、账户或启动服务；**只允许在本套专用库执行，导入会重置列出的同名对象**。

```sh
mysql -h YOUR_HOST -P YOUR_PORT -u YOUR_USER -p YOUR_PRACTICE_DATABASE < setup-mysql.sql
mysql -h YOUR_HOST -P YOUR_PORT -u YOUR_USER -p YOUR_PRACTICE_DATABASE < 7.sql
psql -X -h YOUR_HOST -p YOUR_PORT -U YOUR_USER -d YOUR_PRACTICE_DATABASE -v ON_ERROR_STOP=1 -f setup-postgresql.sql
psql -X -h YOUR_HOST -p YOUR_PORT -U YOUR_USER -d YOUR_PRACTICE_DATABASE -v ON_ERROR_STOP=1 -f 8.sql
```

第 04 套的权限题需要额外两个连接及在**自有隔离服务**中创建测试账户/角色的权限；不得在共用服务器更改他人的账户。MySQL 的 DDL 会隐式提交，不能仅凭 ROLLBACK 撤销建表/授权。PostgreSQL 可在独立数据库中验证并清理。

本机原有两种服务器有响应，但无现成认证；作者使用另外创建的临时隔离实例，已实际验证全部 8 道方言题参考实现。MySQL 兼容实例自报 `VERSION()=26.7.0`，PostgreSQL 为 `18.6`；未声称在所有目标 MySQL 8.0 版本实测。临时凭据和一次性路径不写进仓库。没有环境的学习者可以先完成前 6 题并记录后两题待执行，不能将文档查阅记作实际运行。

首批 24 道 SQLite 题的完整结果、列名、排序、NULL、并列、参数注入样式与事务回滚均已在临时库逐题核对，固定输入重复重建与独立自检均通过。服务器验证覆盖精确金额、枚举/外键拒绝、毫秒、过程重复调用、外层回滚、真实日期类型、范围端点、查询计划，以及实际普通账户/角色的视图可读、基础表读写拒绝、收回后拒绝。参考实现只在 `/tmp`，作答仍空白；环境自检不判题。

## 参考范围

对齐 [Week 6 官方笔记](https://cs50.harvard.edu/sql/notes/6/)与此前视图、索引、事务、写入和关系知识。复制/分片使用单机固定数据**模拟概念**，不是部署了真实分布式系统。服务器语法参考 MySQL/PostgreSQL 官方手册；具体新语法在相应题目就近说明。

题目、数据与脚手架为 AI 原创。官方课程归 CS50 / Harvard University，见[课程许可](https://cs50.harvard.edu/sql/license/)。参考答案只在项目外临时验证，不写入题组。
