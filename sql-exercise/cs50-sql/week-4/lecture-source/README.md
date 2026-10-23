# Week 4 · 课堂源码

实际来源：[本周视频页](https://cs50.harvard.edu/sql/weeks/4/) 的 Source Code → [Zip](https://cdn.cs50.net/sql/2023/x/lectures/4/src4.zip)。下载于 2026-10-23，保留包内全部 6 个 SQL 与 4 个数据库；61 行整行注释已译为中文，非注释 SQL、标识符和查询字面量保持原样。

原包与各文件的原始 SHA-256、译后 SHA-256、字节数见 [sources.json](sources.json)。数据库没有改动。网页、参考答案和临时验证库没有放入项目。

另已核对视频页链接的 [Source Code Index](https://cdn.cs50.net/sql/2023/x/lectures/4/src4/)：索引中的 5 个 SQL 与 Zip 对应文件逐字一致，索引额外的 README 原文保存在 [README.official.txt](README.official.txt)。索引不列出 Zip 内的 `network.db`、`soft_deletion.sql`，本地仍完整保留。官方 README 还列了 `cte.sql`，但 Zip 和实际索引均没有它，直接资源 URL 与 `?download` 均返回 HTTP 404；不把错误页或自编文件冒充官方源码。CTE 的官方示例仍位于 `aggregating.sql`，可运行版本见笔记。

## 文件与前提

| 源码 | 数据库与用途 |
|---|---|
| [simplifying.sql](simplifying.sql) | `longlist.db`；用作者、署名和书籍的连接简化查询 |
| [aggregating.sql](aggregating.sql) | `longlist.db`；汇总视图、临时视图、CTE；最后一段有官方语法笔误 |
| [partitioning.sql](partitioning.sql) | `longlist.db`；按入围年份划分逻辑子集 |
| [securing.sql](securing.sql) | `rideshare.db`；隐藏乘客姓名；文件开头另含空库建表与插入 |
| [soft_delete.sql](soft_delete.sql) | `mfa.db`；软删除与 `INSTEAD OF` 触发器，包含一次刻意报错 |
| [soft_deletion.sql](soft_deletion.sql) | `mfa.db`；同一演示的另一个官方版本，包含相同对象名 |
| [network.db](network.db) | 包内附带的用户与连接数据，本周 6 个脚本未引用，原样保留 |

`longlist.db` 包含 78 本书、72 位作者、604,173 条评分；`mfa.db` 含 4 件藏品，`rideshare.db` 含 4 条行程，`network.db` 含 11 位用户与 8 条连接。它们是课堂样本，不代表实时业务数据。

## 在临时副本中运行

从仓库根目录执行：

```sh
cd sql-exercise/cs50-sql/week-4/lecture-source
cp longlist.db /tmp/week4-longlist-demo.db
sqlite3 /tmp/week4-longlist-demo.db
```

交互终端中：

```text
.headers on
.mode column
PRAGMA foreign_keys = ON;
.read simplifying.sql
.schema
```

重复创建同名视图会报错。需要重试时，换一个新副本，或有意识地删除对应视图；不要反复叠加写入演示。各文件应逐段读，不建议把 6 个脚本接起来批量运行。

## 官方笔误与刻意报错

- `aggregating.sql` 的最后一个 CTE 在右括号后多一个逗号，外层 `SELECT "year" ROUND(...)` 又缺少逗号。原文件完整保留；正确可运行的同主题示例见[笔记](../notes/note.md)。此错误不是 CTE 的预期行为。
- 该文件会删除 `average_book_ratings`，之前创建的临时视图 `average_ratings_by_year` 因而失去依赖，再查询会报错。重新创建依赖或使用独立 CTE。
- `securing.sql` 开头创建 `rides`；附带的 `rideshare.db` 已有该表与 4 行数据。若对它整份 `.read`，会先遇到“表已存在”，继续插入还会重复数据。可在新的空库执行整份脚本；使用附带库时从查询段开始，不重复建表、插入。
- 两个软删除文件都先对没有替代触发器的视图执行 `DELETE`，这是**刻意报错**，不会删除原表行。继续阅读后续触发器定义，再重新尝试这一条删除。`sqlite3 -bail` 会在预期错误处停止，因此不要用它把整份演示当作应零错误的脚本。
- `soft_delete.sql` 和 `soft_deletion.sql` 是替代版本，不能在同一库连续执行：第二次添加 `deleted`、创建视图和触发器都会冲突。选择其中一个新副本即可。
- `INSTEAD OF` 的写入会改变底表；`DROP VIEW` 只删除定义。给视图匿名列不会限制拥有 SQLite 文件的人读取原表。

## 来源与许可

CS50 / Harvard University。中文注释和说明为本地整理；按[课程许可](https://cs50.harvard.edu/sql/license/)及 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)保留署名与相同方式共享。重新获取原版时按清单下载原 Zip，先检查自己的本地改动。
