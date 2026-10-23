# Week 6 · 扩展与数据库服务器

本周资料用于提前准备与复习，不表示学习者已经看完视频、完成作业或掌握知识。按“视频 → 自行简易笔记 → AI 润色 → 复习 → 官方作业 → 原创练习”推进；两类练习逐套检查，由学习者修改答案。

- [官方视频](https://cs50.harvard.edu/sql/weeks/6/)
- [个人复习笔记](notes/note.md)
- [课堂源码及运行前提](lecture-source/README.md)
- [全部官方作业及选择分支](psets/README.md)
- [原创持续练习](practice/README.md)

Week 6 涉及 SQLite、MySQL 和 PostgreSQL。文件扩展名相同不代表方言相同：服务器 SQL 必须在对应服务执行，不能以 SQLite 执行成功代替服务端验证。学习者运行说明不自动安装或启动服务；作者使用项目外的临时隔离实例验证笔记与原创参考实现，不接触本机已有服务的数据或账户。

本批包含 26 个官方 SQL 源码、1 份红线 CSV、官方作业三份 distribution（含 Python/Java 两个分支）、4 套共 32 题原创练习。笔记的 10 个 SQL 代码块、原创 24 道 SQLite 题及 8 道服务器题均已分别实际验证；官方作业已核对原始输入与 starter，并在项目外用参考设计验证 Connect 的六项验收情境，项目作答保持空白。MySQL 兼容实例自报版本 `26.7.0`，PostgreSQL 为 `18.6`；不把这些结果声称为在所有 MySQL 8.0 小版本均执行过。
