# Week 2 · 课堂源码

来源：[Week 2 官方视频页](https://cs50.harvard.edu/sql/weeks/2/) → Source Code → [Zip](https://cdn.cs50.net/sql/2023/x/lectures/2/src2.zip)。下载日期：2026-10-22。

官方 `src2/` 中的 12 个 SQL 文件已保存在本目录，英文注释已结合实际语句译为中文，SQL 本身保持原样。原包没有数据库、CSV 或 PDF；本周需要自行运行建表语句创建演示数据库。原文件与译后校验值见 [sources.json](sources.json)。

## 文件与演示顺序

| 文件 | 对比的变化 |
|---|---|
| [schema0.sql](schema/schema0.sql) | 创建乘客、车站和访问记录表，暂不指定类型 |
| [schema1.sql](schema/schema1.sql) | 添加类型亲和性 |
| [schema2.sql](schema/schema2.sql) | 添加主键与外键 |
| [schema3.sql](schema/schema3.sql) | 添加车站名称唯一、名称和线路非空等约束 |
| [schema4.sql](schema/schema4.sql) | 改为交通卡、车站与刷卡记录模型 |
| [schema5.sql](schema/schema5.sql) | 为刷卡类型、时间和金额添加非空约束 |
| [schema6.sql](schema/schema6.sql) | 为时间添加默认值 |
| [schema7.sql](schema/schema7.sql) | 限定刷卡类型，并拒绝金额为零 |
| [alter0.sql](alter/alter0.sql)～[alter3.sql](alter/alter3.sql) | 删除表、重命名表、添加列，再修正列名 |

`schema0`～`schema7` 是不同版本的完整演示，**每个文件开头都会删除已有演示表**，不用于逐步保留数据的迁移。只在专用课堂数据库中运行。

## 创建课堂数据库

在项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/lecture-source
sqlite3 mbta-demo.db
```

进入 SQLite 后，选择当前视频对应的版本，例如：

```text
.headers on
.mode column
.read schema/schema0.sql
.schema
```

要观察下个版本，读相应的文件后再执行 `.schema`。这里只建表，没有数据；查询没有结果行是正常现象。Psets 和额外练习使用各自的数据库，不共用这个文件。

## 单独观察 ALTER

使用另一个新文件，先准备仍含 `riders`、`visits` 的无外键版本：

```sh
sqlite3 alter-demo.db
```

```text
.read schema/schema1.sql
.read alter/alter0.sql
.schema
.read alter/alter1.sql
.schema
.read alter/alter2.sql
.schema
.read alter/alter3.sql
.schema
.quit
```

这条链演示结构修改，不代表交通卡业务已经完整迁移。`schema4` 以后已没有 `riders`、`visits`，不能接着运行这组 ALTER；带外键的旧版本也不能通过删除乘客表就得到完整的新设计。`ttpe` 是刻意拼错的列名，供最后一步改为 `type`。

## 阅读时需要区分的规则

官方示例用于展示设计过程。`NOT NULL` 拒绝的是 `NULL`，并不自动拒绝空字符串；外键列通常可以重复，也不自动非空。SQLite 普通表的类型亲和性并不是严格类型检查，复合主键列需要非空时应明确声明；这些边界可在[额外练习](../practice/README.md)中观察。

自己验证外键时，每个新连接先运行 `PRAGMA foreign_keys = ON;`，并用 `PRAGMA foreign_keys;` 确认返回 `1`。不要把演示数据库结构直接当作所有业务约束都已齐全的最终方案。

## 来源与恢复

重新下载官方 Zip 即可恢复原版源码；恢复会取回英文注释，复制前检查本地修改。下载链接中的 `2023` 是官方资源路径，保留原样。

资料来自 CS50 / Harvard University，中文注释和说明为本地整理，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，见[课程许可](https://cs50.harvard.edu/sql/license/)。规则核对：[类型与亲和性](https://www.sqlite.org/datatype3.html)、[建表与约束](https://www.sqlite.org/lang_createtable.html)、[外键](https://www.sqlite.org/foreignkeys.html)、[ALTER TABLE](https://www.sqlite.org/lang_altertable.html)。
