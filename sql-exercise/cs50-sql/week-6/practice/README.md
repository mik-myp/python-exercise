# Week 6 Practice

4 套练习，按顺序做。这些是 AI 拟题，用来巩固 Week 6，不是官方翻译。

难度规则：同一套里，后一题比前一题多一个类型边界、操作路径、路由判断或权限层；下一套从上一套后半段接着开始，最后一题更难。每套前 6 题用 SQLite，后 2 题分别用 MySQL 和 PostgreSQL。SQLite 的结果不能代替另外两种数据库的验证。

SQLite 题导入该套的 `setup.sql`。MySQL 题导入 `setup-mysql.sql`，PostgreSQL 题导入 `setup-postgresql.sql`。参数题在客户端里绑定参数，不要把输入拼进 SQL。

1. [交通卡](01-transit-types/README.md)：聚合、视图、事务、索引和精确类型
2. [美术馆](02-gallery-operations/README.md)：空关联、幂等操作、参数和日期迁移
3. [海洋观测](03-observation-routing/README.md)：固定分配、范围路由、副本差异和计划
4. [行程访问](04-rides-access/README.md)：少暴露列、参数核对、注入边界和最小权限
