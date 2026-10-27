# Week 6 · 官方 Psets

按 [Problem Set 6 实际总页](https://cs50.harvard.edu/sql/psets/6/)准备，获取日期为 2026-10-23。官方要求完成 Happy to Connect (Sentimental)、From the Deep，再在 Don't Panic! (Sentimental) 的 Python/Java 中选一个。两个语言分支均备齐，结合已有 Python 背景建议优先 Python；不是要求两个都做。

| 练习 | 内容 | 环境 |
|---|---|---|
| [Happy to Connect (Sentimental)](sentimental-connect/README.md) | LinkedIn 的 MySQL 结构设计，空白 `schema.sql` | MySQL 8.0 学习服务器 |
| [From the Deep](deep/README.md) | 随机、按小时、按哈希分区的三项书面分析，原始 `answers.md` | 阅读与写作，无需数据库服务 |
| [Don't Panic! · Python](dont-panic-python/README.md) | 使用 Python 连接 SQLite 并修改管理员密码 | SQLite；官方路线用 `cs50`，本地也可用 Python 标准库 |
| [Don't Panic! · Java](dont-panic-java/README.md) | 相同任务的 Java 分支 | SQLite、JDK、官方附带 JDBC JAR |

逐套按“作答 → 检查 → 自己修改 → 再检查”推进。检查结果在对话说明，不写 `review.md`，AI 不直接覆盖作答。资料备齐不代表学习者已完成或掌握。

## 文件与来源

已下载三份真实官方 distribution：`deep.zip`、`dont-panic-python.zip`、`dont-panic-java.zip`。所有包成员原样保留，包含两份独立 `dont-panic.db`、两份 `reset.sql`、官方 starter 和 Java 驱动。Happy to Connect 官方没有下载包或初始数据库；需要自己设计，新建的 `schema.sql` 只有注释和作答空白。

[sources.json](sources.json)记录实际页面与下载链接、页面/Zip/包成员 SHA-256；不把官方网页或讲解答案缓存入库。Java 的 JAR 是官方包原样附带的第三方二进制依赖，另见分支说明和包内许可。

## 本地环境与检查边界

Don't Panic 两分支使用各自 `work.db` 副本，原始 `dont-panic.db` 作为可恢复输入保留。可用 `sqlite3 -bail` 或可视化客户端查看结构、输入完整性和运行结果，无需 check50 或 submit50。From the Deep 没有 SQL 答案或自动评分脚本。

作者使用项目外的临时隔离实例，实际验证了笔记、原创练习的服务器 SQL，以及 Happy to Connect 六项验收情境的参考设计；参考设计只用于确认题目可以实现，没有放入项目。**学习者的结构作答仍为空白，完成后需按自己的实现重新执行检查**；资料验证不表示作业已经通过。

## 来源与致谢

题目来自 CS50 / Harvard University，中文说明与明确标注的 AI 验收情境为本地整理，保留官方要求。参见[课程许可](https://cs50.harvard.edu/sql/license/)与 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
