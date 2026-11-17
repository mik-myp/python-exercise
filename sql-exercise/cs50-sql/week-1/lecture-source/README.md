# Week 1 · 课堂源码

最近更新：2026-11-17

[本周中文笔记](../notes/note.md)

来源：[Week 1 官方页面](https://cs50.harvard.edu/sql/weeks/1/)中 Lecture → Source Code → [Zip](https://cdn.cs50.net/sql/2023/x/lectures/1/src1.zip)。下载日期：2026-10-21。

压缩包的 `src1/` 内容直接放在本目录。SQL 注释已译为中文；原注释与查询含义不一致时，按实际 SQL 准确表述。查询语句、CSV、PDF 和数据库保持不变。原始资源路径中的 `2023` 按官网链接保留。

文件清单及校验信息见 [sources.json](sources.json)：`bytes`、`sha256` 是官方原文件的大小和校验值，`local_bytes`、`local_sha256` 是翻译后 SQL 文件的大小和校验值。

## 文件内容

| 文件 | 用途 | 对应数据库 |
|---|---|---|
| [nested.sql](nested.sql) | 子查询示例 | `longlist.db` |
| [joins.sql](joins.sql) | 表关联示例 | `sea_lions.db` |
| [sets.sql](sets.sql) | 集合运算示例 | `longlist.db` |
| [groups.sql](groups.sql) | 分组与聚合示例 | `longlist.db` |
| `longlist.db` | 图书入围名单的多表数据库，含图书、作者、译者、出版社、评分及关联表 | — |
| `sea_lions.db` | 海狮及其迁徙记录，含 `sea_lions`、`migrations` 两张表 | — |
| `*.csv`、`csv/*.csv` | 随源码提供的原始数据，保留官方的两处副本 | — |
| [src1.pdf](src1.pdf) | 压缩包中附带的课堂源码 PDF | — |

## 本地使用

新检出先按[恢复说明](#恢复与许可)获取数据库，再从项目根目录运行图书示例：

```sh
cd sql-exercise/cs50-sql/week-1/lecture-source
sqlite3 -readonly longlist.db
```

进入后：

```text
.headers on
.mode column
.tables
.schema books
.read nested.sql
.quit
```

海狮关联示例使用另一个数据库。在本目录启动：

```sh
sqlite3 -readonly sea_lions.db
```

然后查看 `joins.sql`，逐条执行其中的示例，或运行 `.read joins.sql`。其他三个 SQL 文件使用 `longlist.db`。

文件中的每条查询用于演示一个步骤或写法，推荐对照中文注释逐条运行和观察；SQL 查询语句保留官方原样。`sets.sql` 的作者与译者合并演示中，`UNION` 前的 `SELECT` 末尾有一个多余分号；执行这一段时应去掉中间分号，只在整个组合查询末尾保留分号。笔记中的对应示例已使用完整、可运行的写法。自己的 Psets 作答放在同周的 `psets/`。

本周的 `longlist.db` 与 Week 0 同名，但结构不同，不能互换使用；此处无需先导入 CSV，数据库已经包含数据。

## 恢复与许可

`longlist.db` 和 `sea_lions.db` 不随 Git 分发。首次使用时下载上面的官方 Zip，在临时目录解压，把 `src1/` 下缺失的这两个数据库复制到本目录。源码、CSV、PDF 随 Git 提供，不需要用压缩包覆盖；需要确认原件时按 `sources.json` 的官方哈希校验。

官方课堂资料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)使用；课程资料及本中文说明采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
