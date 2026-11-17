# CS50 SQL 学习资料

最近更新：2026-11-17

本目录覆盖 [CS50 SQL](https://cs50.harvard.edu/sql/) Week 0～6。学习范围、前进条件与实际进度分别见[学习路线](../../学习路线.md)和[学习背景](../../学习背景.md)；资料与练习流程见[本地规范](规范.md)。[官方期末项目](https://cs50.harvard.edu/sql/project/)独立于周次，当前 S1 未纳入，也未在仓库配置其模板。

| 周内目录 | 职责 |
|---|---|
| `lecture-source/` | 官方课堂源码及随附数据，中文注释、来源及运行说明另有标记 |
| `notes/` | AI 对照课堂源码与官方笔记编写的复习笔记，学习者复查并运行示例 |
| `psets/` | 英译中的官方题目，附适用的原始分发资料、作答文件和明确标注的本地说明 |
| `practice/` | AI 生成的额外练习，固定输入及脚手架与学习者作答分开识别 |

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

- [SQLBolt](https://sqlbolt.com/)：按需补充的交互练习。

- [官方主题覆盖矩阵](官方覆盖矩阵.md)：官方标题与本地笔记、课堂源码的覆盖审计索引。
- [源码执行地图](源码执行地图.md)：各周源码的执行方式、状态要求和常见校正入口。
- [官方笔记对比历史审计](官方笔记对比与笔记重规划.md)：2026-10-27～29 的历史核对证据，不作为当前学习规则。

## 数据与作答

运行前查看该周的源码或题目说明。部分早期官方数据库仅保存在本机，新检出时按相应周次恢复；原 ZIP 通常不随仓库保存。官方输入、可重建的练习库和可填写的作答文件用途不同。涉及写入、结构变更或多连接时按说明使用专用工作库；需要服务器方言时按题目选择对应数据库。

课程资料署名 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)使用；各目录记录具体来源、改编及第三方素材许可。
