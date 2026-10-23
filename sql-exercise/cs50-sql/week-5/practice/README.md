# Week 5 原创持续练习

以下均为 **AI 原创拟题**，不冒充 CS50 官方作业。首批 4 套，每套 8 题，共 32 题；后续按实际困难追加，不以完成题量证明掌握。

1. [图书检索](01-library-indexes/README.md)：单列、覆盖、部分索引与 VACUUM。
2. [包裹调度](02-parcel-workload/README.md)：查询工作负载、复合索引、关联与视图。
3. [钱包转账](03-wallet-transactions/README.md)：提交、撤销、约束失败与业务不变量。
4. [活动抢票](04-ticket-concurrency/README.md)：双连接交错、旧值决策、锁冲突与提交重试。

先完成当周官方 Psets，再按套推进。每套作答后在对话请求检查，按“检查 → 自己修改 → 再检查”循环；可以分题检查，可选优化不阻止通过。不覆盖作答、不生成检查记录文档。

## 共同用法

每套均有固定、可重建的 `setup.sql`、可独立执行的 `self-test.sql` 与空白 `1.sql`～`8.sql`。建库及环境检查是提供的脚手架，不是题目答案。在所选题组目录运行：

```sh
work_dir=$(mktemp -d /tmp/sql-week5-practice.XXXXXX)
sqlite3 -bail "$work_dir/practice.db" < setup.sql
sqlite3 -bail -header -column "$work_dir/practice.db" < self-test.sql
sqlite3 "$work_dir/practice.db"
```

把输出的临时目录路径保留在终端中；第二个终端须输入同一个完整路径，不能另建一个数据库。每个新连接先执行 `PRAGMA foreign_keys = ON;`。需要多连接时按题目指定顺序切换，不依赖手速，也不按编号将整份双连接答案喂给一个终端。

`setup.sql` 会重置本套同名表、视图、索引及数据，只在本套独立临时库运行；不会改 SQL 文件。执行重置前结束事务并关闭其他连接，尤其是抢票题。`self-test.sql` 检查**初始输入环境**的结构、固定数据、索引初态与完整性，不读取编号文件，不判断答案；完成写入题后检查失败不表示作答错误，应先按要求重建再自检。

题目中的 `EXPLAIN QUERY PLAN` 用于比较访问方式，普通 SELECT 用于核对结果，二者都要观察。小规模固定数据不适合承诺计时倍数；没有要求时，不强制消灭所有 SCAN 或临时排序。为初始表之外的练习索引选择方案，只要满足题目约束和实际计划即可。

参考实现仅在项目外临时库用于验证，没有写入题组。题组与数据为 AI 原创；知识范围对齐 [CS50 Week 5](https://cs50.harvard.edu/sql/notes/5/)，使用前周已经介绍的建表、写入、关联、聚合和视图。无需在线判题或提交工具。资料准备不表示学习完成。
