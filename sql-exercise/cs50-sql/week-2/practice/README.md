# Week 2 Practice

6 套练习，用来巩固建表、类型、约束和改表。前几套先处理一张表或一种规则，后面再处理多表关系。查询只用来检查自己设计的表，不提前使用触发器或视图。

在可视化 SQLite 客户端中为每套新建数据库。新连接要开启外键。设计题先写 `schema.sql`，再导入该套的 `seed.sql`。探针文件会自己回滚，逐个运行，看它是成功还是被拒绝。

1. [类型观察室](01-type-lab/README.md)：声明类型和实际存储
2. [社区会员卡](02-members/README.md)：非空、唯一、默认值和检查
3. [校园选课](03-campus/README.md)：多对多和组合主键
4. [读书会资料](04-book-club/README.md)：对象和关系分开
5. [小店订单](05-orders/README.md)：金额和明细约束
6. [会员签到表升级](06-schema-evolution/README.md)：保留数据地改表
