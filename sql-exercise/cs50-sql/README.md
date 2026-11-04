# CS50 SQL 学习资料

这里按周汇总笔记、课堂源码、官方作业和原创练习。实际学习进度见根目录[学习背景](../../学习背景.md)，后续技术栈安排见[学习路线](../../学习路线.md)，学习流程与作答检查遵循[规范](../../规范.md)。

## 按周阅读

| 周次 | 主题 | 本地笔记 | 课堂源码 | 官方作业 | 持续练习 |
|---|---|---|---|---|---|
| [Week 0](week-0/README.md) | 查询 | [笔记](week-0/notes/note.md) | [源码](week-0/lecture-source/README.md) | [Psets](week-0/psets/README.md) | [持续练习](week-0/practice/README.md) |
| [Week 1](week-1/README.md) | 关系与多表查询 | [笔记](week-1/notes/note.md) | [源码](week-1/lecture-source/README.md) | [Psets](week-1/psets/README.md) | [持续练习](week-1/practice/README.md) |
| [Week 2](week-2/README.md) | 表设计与约束 | [笔记](week-2/notes/note.md) | [源码](week-2/lecture-source/README.md) | [Psets](week-2/psets/README.md) | [持续练习](week-2/practice/README.md) |
| [Week 3](week-3/README.md) | 写入与触发器 | [笔记](week-3/notes/note.md) | [源码](week-3/lecture-source/README.md) | [Psets](week-3/psets/README.md) | [持续练习](week-3/practice/README.md) |
| [Week 4](week-4/README.md) | 视图与 CTE | [笔记](week-4/notes/note.md) | [源码](week-4/lecture-source/README.md) | [Psets](week-4/psets/README.md) | [持续练习](week-4/practice/README.md) |
| [Week 5](week-5/README.md) | 索引、事务与并发 | [笔记](week-5/notes/note.md) | [源码](week-5/lecture-source/README.md) | [Psets](week-5/psets/README.md) | [持续练习](week-5/practice/README.md) |
| [Week 6](week-6/README.md) | 数据库扩展与访问控制 | [笔记](week-6/notes/note.md) | [源码](week-6/lecture-source/README.md) | [Psets](week-6/psets/README.md) | [持续练习](week-6/practice/README.md) |

## 总索引

- [官方主题覆盖矩阵](官方覆盖矩阵.md)：官方标题与本地笔记、课堂源码的覆盖审计索引。
- [源码执行地图](源码执行地图.md)：各周源码的执行方式、状态要求和常见校正入口。
- [官方笔记对比历史审计](官方笔记对比与笔记重规划.md)：2026-10-27～29 的历史核对证据，不作为当前学习规则。

## 练习方式

官方作业与原创练习各用独立数据库，不混用课堂数据库。涉及写入和结构修改时，按对应说明重建或复制练习库，再执行自己的作答。

SQLite 练习可使用本地 `sqlite3` 或可视化客户端，文中的命令是可选自测方式。Week 6 的 MySQL 等方言任务按各题说明选择对应数据库环境，不能把其他数据库的语句直接交给 SQLite。作答文件留给学习者完成，自测脚手架用于核对环境和观察结果，不自动证明答案正确。

课程与源码来自 CS50 / Harvard University，中文说明为本地整理；各周保留来源、校验信息与[课程许可](https://cs50.harvard.edu/sql/license/)。
