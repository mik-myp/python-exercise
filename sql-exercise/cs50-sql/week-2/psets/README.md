# CS50 SQL · Week 2 练习

最近更新：2026-12-02

[官方 Problem Set 2](https://cs50.harvard.edu/sql/psets/2/) · [Week 2 视频](https://cs50.harvard.edu/sql/weeks/2/) · [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)

## 本周练习

本周主题是 **Designing**：从业务需求出发，独立设计 SQLite 数据库的表结构、数据类型与约束。官方要求完成以下全部三套题，没有二选一。

| 练习 | 设计对象 | 中文题目 | 作答文件 |
|---|---|---|---|
| ATL | 旅客、值机、航空公司、航班 | [开始设计](atl/README.md) | [atl/schema.sql](atl/schema.sql) |
| Happy to Connect | 用户、学校、公司及其关系 | [开始设计](connect/README.md) | [connect/schema.sql](connect/schema.sql) |
| Union Square Donuts | 原料、甜甜圈、顾客、订单 | [开始设计](donuts/README.md) | [donuts/schema.sql](donuts/schema.sql) |

> **注意**：本周三套题均无官方初始数据库、distribution 压缩包或 SQL 模板。这里的 `schema.sql` 是空白作答文件，需要你从零编写建表语句，不再像前两周那样从现成库导出结构。官方也不要求提交 ER 图（可以在草稿纸上画图辅助设计）。

## 作答方式

每套题都在对应目录的 `schema.sql` 中编写建表语句，满足业务需求并能表示全部官方样例。表数、表名、列名、键、类型与约束均由你设计，原题没有指定固定标识符或查询别名。

各题文档明确区分三类信息：

- **官方要求**：译自 CS50 官方原题的业务需求与全部示例数据。
- **本地澄清**：对单位、时间格式或样例口径做补充说明，不增加额外官方限制。
- **本地验收场景**：为开放设计整理的最小测试场景与输出约定（A1～A10、C1～C12、D1～D12），方便自测与复核；不限定唯一 Schema，固定英文列名仅用作查询输出别名。

只要能准确表示数据、找回关系并做好规范化（避免重复存储同一事实、避免把多个值挤进同一字段），不同的设计方案都可以。

## 使用方式

以 ATL 为例，从项目根目录进入对应目录并打开 SQLite：

```sh
cd sql-exercise/cs50-sql/week-2/psets/atl
sqlite3 atl.db
```

在 SQLite 提示符中先开启外键检查：

```sql
PRAGMA foreign_keys = ON;
```

再执行点命令加载建表脚本并查看结构：

```text
.bail on
.read schema.sql
.tables
.schema
```

`sqlite3 atl.db` 只负责打开或新建数据库，执行 `.read schema.sql` 后才会真正建表。每次新建 SQLite 连接都需要重新开启 `PRAGMA foreign_keys = ON;`。Connect 与 Donuts 在各自目录分别使用 `connect.db`、`donuts.db`。

修改设计后，推荐在内存空库中快速验证建表语句，避免旧表干扰：

```sh
sqlite3 -bail :memory: 'PRAGMA foreign_keys = ON;' '.read schema.sql' '.schema'
```

内存库在命令结束后自动销毁。官方也提示可用 `DROP TABLE tablename` 删除旧表；若表内已有数据需先备份，删除多个关联表时留意依赖顺序。

## 自测步骤

1. 在临时空库运行完整的 `schema.sql`，确认表结构与约束成功建立。
2. 在临时库中自行写入官方样例与测试数据（验证用的插入和查询脚本放在 `/tmp` 即可，不要写进 `schema.sql`）。
3. 按各题的本地验收场景逐项核对查询结果、数量与边界条件。
4. 检查关系是否存在歧义、字段是否缺失，以及同一事实是否被不必要地重复存储。

同时在 SQLite 中运行两项完整性检查：

```sql
PRAGMA foreign_key_check;
PRAGMA integrity_check;
```

正常情况下，第一条无输出，第二条返回一行 `ok`。注意这两条只验证物理完整，不能替代业务设计与规范化检查；各题的预期行列数也仅对应本地验收场景，并非官方唯一标准。

## 来源与许可

三套题目均整理自 CS50 / Harvard University 官方 Problem Set 2（中文为本地整理，非官方译文）；在线检查与提交流程已替换为本地自测，本地验收场景在各题中单独标明。

课程内容及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。原题链接与校验记录见 [sources.json](sources.json)。
