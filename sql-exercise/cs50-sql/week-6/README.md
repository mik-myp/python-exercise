# CS50 SQL · Week 6

本周主题是 Scaling：从 SQLite 迁移到 MySQL、PostgreSQL，理解方言差异、扩展、权限控制和注入防护。

| 入口 | 内容 |
|---|---|
| [官方视频](https://cs50.harvard.edu/sql/weeks/6/) | 课程视频与本周资源下载入口 |
| [官方笔记](https://cs50.harvard.edu/sql/notes/6/) | 本周课程原始说明 |
| [本地笔记](notes/note.md) | 中文复习讲义：MySQL／PostgreSQL 类型、存储过程、扩展与访问控制 |
| [课堂源码](lecture-source/README.md) | 官方源码、MySQL／PostgreSQL 脚本、中文注释与校验清单 |
| [官方 Psets 中文说明](psets/README.md) | 全部作业及选择分支（含 Python／Java 两条路线） |
| [额外持续练习](practice/README.md) | 3 套、23 题，含参数绑定与 MySQL／PostgreSQL 对照 |

按“视频 → 自行记录简易笔记 → AI 补充润色 → 复习 → 官方 Psets → 额外持续练习”推进。官方与原创练习逐套作答、请求检查、自行修改、再检查；可分题检查，可选优化不阻止通过。

Week 6 涉及 SQLite、MySQL 和 PostgreSQL。文件扩展名相同不代表方言相同：服务器 SQL 必须在对应服务执行，不能以 SQLite 执行成功代替服务端验证。学习者运行说明不自动安装或启动服务；作者使用项目外的临时隔离实例验证笔记与原创参考实现，不接触本机已有服务的数据或账户。

本批包含 26 个官方 SQL 源码、1 份红线 CSV、官方作业三份 distribution（含 Python/Java 两个分支）、3 套共 23 题原创练习。笔记的 10 个 SQL 代码块、原创 17 道 SQLite 题及 6 道服务器题均已分别实际验证；官方作业已核对原始输入与 starter，并在项目外用参考设计验证 Connect 的六项验收情境，项目作答保持空白。MySQL 兼容实例自报版本 `26.7.0`，PostgreSQL 为 `18.6`；不把这些结果声称为在所有 MySQL 8.0 小版本均执行过。

来源：CS50 / Harvard University，官方材料及本地中文改编遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；资源来源和哈希见各目录清单。
