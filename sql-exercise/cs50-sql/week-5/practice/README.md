# Week 5 Practice

4 套练习，用来巩固索引、查询计划和事务。每套按 1 到 8 在同一个库里接着做。需要两个连接的题，两个连接打开同一个数据库。新连接要开启外键。

在可视化 SQLite 客户端中导入该套的 `setup.sql`。查看计划时使用查询计划，不要把一次快慢当成结论。

1. [图书检索](01-library-indexes/README.md)：单列、覆盖和部分索引
2. [包裹调度](02-parcel-workload/README.md)：按查询选择索引
3. [钱包转账](03-wallet-transactions/README.md)：提交、回滚和约束失败
4. [活动抢票](04-ticket-concurrency/README.md)：两个连接看到的不同结果
