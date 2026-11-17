# Week 0 · 课堂源码

最近更新：2026-11-17

[本周中文笔记](../notes/note.md)

来源：[Week 0 官方页面](https://cs50.harvard.edu/sql/weeks/0/)中 Lecture → Source Code → [Zip](https://cdn.cs50.net/sql/2023/x/lectures/0/src0.zip)。下载日期：2026-10-21。

压缩包的 `src0/` 内容直接放在本目录，仅略去 macOS 的 `.DS_Store` 元数据。SQL 注释已译为中文；原注释与查询含义不一致时，按实际 SQL 准确表述。查询语句、CSV 和数据库保持不变。原始资源路径中的 `2023` 按官网链接保留。

文件清单及校验信息见 [sources.json](sources.json)：`bytes`、`sha256` 是官方原文件的大小和校验值，`local_bytes`、`local_sha256` 是翻译后 SQL 文件的大小和校验值。

## 文件内容

| 文件 | 用途 |
|---|---|
| `0-SELECT.sql`～`9-aggregate.sql` | 带编号的课堂示例，依次涉及选列、限制行数、条件、空值、模糊匹配、组合条件、范围、日期、排序和聚合 |
| `SELECT.sql`、`LIMIT.sql`、`WHERE.sql`、`NULL.sql`、`LIKE.sql`、`compound.sql`、`range.sql`、`ORDER BY.sql`、`aggregate.sql` | 按主题命名的另一组官方示例，保留原有文件名 |
| `longlist.db` | 课堂用图书入围名单数据库，包含 `longlist` 表，共 78 条记录 |
| `longlist.csv`、`csv/longlist.csv` | 压缩包提供的 CSV 数据；保留官方的两处副本 |

## 本地使用

新检出先按[恢复说明](#恢复与许可)获取 `longlist.db`，再从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-0/lecture-source
sqlite3 -readonly longlist.db
```

进入后可以查看结构、逐条运行示例，或读取某个 SQL 文件：

```text
.headers on
.mode column
.tables
.schema longlist
.read 0-SELECT.sql
.read "8-ORDER BY.sql"
.quit
```

每个 SQL 文件包含多条课堂演示，部分用于对照错误思路与正确写法，先阅读注释，再观察对应结果。它们是课程参考代码，自己的 Psets 作答保存在同周的 `psets/`。

本周 `longlist.db` 是单表版本；Week 1 的同名数据库采用多表结构，练习时打开对应周次的文件。

## 恢复与许可

`longlist.db` 不随 Git 分发。首次使用时下载上面的官方 Zip，在临时目录解压，把 `src0/longlist.db` 复制到本目录；只恢复缺失的数据库，保留已有数据和中文源码。需要确认原件时按 `sources.json` 的官方哈希校验。

官方课堂资料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)使用；课程资料及本中文说明采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
