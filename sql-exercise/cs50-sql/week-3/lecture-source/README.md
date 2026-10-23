# Week 3 课堂源码

来源为 [官方视频页](https://cs50.harvard.edu/sql/weeks/3/) 实际链接的 [src3.zip](https://cdn.cs50.net/sql/2023/x/lectures/3/src3.zip)，获取日期 2026-10-23。保留包内全部 32 个文件：26 个 SQL、5 个 CSV、1 个上游清单。104 行 SQL 注释已中文化，SQL、点命令、作品名及其他字面量均未改变。

[sources.json](sources.json) 记录归档 SHA-256、原路径、原始与本地文件哈希；[SHA256SUMS](SHA256SUMS) 用于校验本地文件。官方路径清单保留为 [UPSTREAM-README.md](UPSTREAM-README.md)，其中有过时路径，以本说明为准。目录中的重复版本是官方原包内容，不是遗漏清理。

## 在临时库运行

需要本地 `sqlite3` 命令行，支持 `.import --csv --skip 1`。以下从本目录执行，数据库写到 `/tmp`；每组都用全新文件，不在已有学习数据库中执行 schema。

```sh
sqlite3 /tmp/week3-insert.db
```

进入 SQLite 后：

```text
.read schemas/insert/schema.sql
.read insert/insert0.sql
.read insert/insert1.sql
```

`insert0.sql` 会刻意违反 UNIQUE、NOT NULL，各报一次错；此前成功插入的三行保留。正常学习可逐条运行、观察错误；不要把整份脚本当成应零报错的数据初始化。

## 源码与前提

| 主题 | 起点／文件 | 要点 |
|---|---|---|
| 单行与批量插入 | `schemas/insert/schema.sql` → `insert/insert0.sql`、`insert/insert1.sql` | 全新空表；末尾两条是预期约束错误 |
| 完整列 CSV | `insert/import/import0/` | 在该目录执行；先读 `../../../schemas/insert/schema.sql`，再读 `import0.sql` |
| 缺主键 CSV | `insert/import/import1/` | 同上先建空目标表；`temp` 是普通中转表名，不是 TEMP TABLE 关键字 |
| 单表删除 | `schemas/delete/schema0.sql` → `delete/delete0.sql` | 七行起点，执行后剩两行 |
| 外键拒绝 | `schemas/delete/schema1.sql` → `delete/delete1.sql` | 建库后在同一连接启用外键；第一条删除预期失败 |
| 级联删除 | `schemas/delete/schema2.sql` → `delete/delete2.sql` | 建库后启用外键；删除关联行，不删除作品实体 |
| 更新归属 | `schemas/update/schema.sql` → `update/update0.sql` | 第一条故意漏 WHERE，改坏全部归属；重建后单独运行第二条才能观察正确变化 |
| CSV 清洗 | `update/update1.sql`、`update/votes.csv` | 工作目录为 `update/`；先设置 `.mode csv`，再 `.read update1.sql` |
| 触发器 | `schemas/triggers/schema.sql` → `triggers/triggers.sql` | 建库后启用外键；产出 sold、bought 两条流水 |
| 软删除 | `schemas/delete/schema0.sql` → `delete/soft/delete.sql` | 给已有表加列；不能在同一表反复添加同名列 |

外键演示中，每次打开 SQLite 后执行 `PRAGMA foreign_keys = ON;`。这是连接设置，不能依靠上一次连接的状态。`delete1.sql` 中固定编号和子查询删除是两种演示写法；连着执行时第二次通常已经没有匹配行。

## 原包中的其他版本

- `insert/schema.sql`、`update/schema.sql`、`delete/schema0.sql`～`schema2.sql`、`triggers/schema.sql` 是带删除旧表步骤的版本。**这 6 个 schema 文件把 IF NOT EXISTS 写在表名后面，SQLite 会报语法错**；应使用上表中 `schemas/` 下相应的可运行版本，而不是把报错当作本机版本问题。SQL 原文不改动。
- 上述版本的清理顺序先删父表，已有关系库且开启外键时还可能失败或连带删除数据，不用于安全迁移；练习一律从全新或可丢弃库开始。
- `delete/soft/soft_delete.sql` 与 `delete/soft/delete.sql` 是同主题版本；二选一运行，不连续运行。
- `import/import0/`、`import/import1/` 是另一组官方路径，均带清表步骤。`import/import1/import1.sql` 同样把 IF NOT EXISTS 放错位置，是第 7 个含此问题的文件，不能完整成功运行。需要相同主题时，使用上表的 `insert/import/import1/` 路径并先加载正确 schema。
- **`import/import0/import0.sql` 先删表，却没有重建目标结构便直接导入。** 源码照原样保留；要观察“导入已有表”，使用上表的 `insert/import/import0/` 路径及前置 schema。不要把其自动生成表结构当作预期结构。
- `update/update1.sql` 没写 CSV 模式，直接以默认模式运行会把整行误导成一个字段。先 `.mode csv`；清洗用的前缀匹配只对该固定演示数据成立，真实数据应先检查匹配范围。原始 20 条投票中单独的 `Profusion` 仍不匹配脚本的 `Profusion %`，所以执行整份原脚本也不是完全纠错。

## 校验与署名

```sh
shasum -a 256 -c SHA256SUMS
```

本地 SQL 为 CS50 / Harvard University 官方代码的中文注释版本；[课程许可](https://cs50.harvard.edu/sql/license/)。作品资料网址在原注释中保留。使用前阅读各脚本，`DROP TABLE`、无条件 UPDATE、DELETE 均会真正改变数据；不要在整个目录上一键串跑。
