# CS50 SQL · Week 5

最近更新：2026-11-17

本周主题是 Optimizing：索引与查询计划、空间和写入代价、事务与并发。

| 入口 | 内容 |
|---|---|
| [官方视频](https://cs50.harvard.edu/sql/weeks/5/) | 课程视频与本周资源下载入口 |
| [官方笔记](https://cs50.harvard.edu/sql/notes/5/) | 本周课程原始说明 |
| [本地笔记](notes/note.md) | 中文复习讲义：索引、部分索引与 `VACUUM`、事务、锁与竞态 |
| [课堂源码](lecture-source/README.md) | 官方源码、`movies.db`／`bank.db`、中文注释与校验清单 |
| [官方 Psets 中文说明](psets/README.md) | In a Snap、your.harvard |
| [额外持续练习](practice/README.md) | 4 套、32 题，含查询计划、事务边界与多连接并发 |

课程入口见 [CS50 SQL](../README.md)，选练与并发前置安排见 [学习路线](../../../学习路线.md#四并行线--cs50-sql)。

资料中的输入自检只检查练习环境，不判定答案，也不替代逐题检查。涉及写入、索引或多连接的题目使用各自的可丢弃副本。来源：CS50 / Harvard University，官方材料及本地中文改编遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；资源来源和哈希见各目录清单。
