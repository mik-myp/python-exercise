# CS50 SQL · Week 2 练习

[官方 Problem Set 2](https://cs50.harvard.edu/sql/psets/2/) · [Week 2 视频](https://cs50.harvard.edu/sql/weeks/2/) · [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)

## 本周练习

本周主题是 Designing：从业务需求出发，设计 SQLite 数据库的结构、类型和约束。官方要求完成以下三套，没有二选一。

| 练习 | 设计对象 | 中文题目 | 作答文件 |
|---|---|---|---|
| ATL | 旅客、值机、航空公司、航班 | [开始设计](atl/README.md) | [atl/schema.sql](atl/schema.sql) |
| Happy to Connect | 用户、学校、公司及其关系 | [开始设计](connect/README.md) | [connect/schema.sql](connect/schema.sql) |
| Union Square Donuts | 原料、甜甜圈、客户、订单 | [开始设计](donuts/README.md) | [donuts/schema.sql](donuts/schema.sql) |

**本周的 `schema.sql` 是空白作答文件，需要你编写建表语句。** 它不再是前两周从现成数据库导出的结构说明。三套均无官方初始数据库、distribution 压缩包或 SQL 模板；原题要求自己创建目录和文件，此处仅代为创建空文件。

2026-10-22 已核对三套原题全篇：没有官方 ER 图提交要求，也没有另列可选挑战。因此不添加预画的关系图、虚构的图模板或额外挑战。可以先在草稿上画关系帮助设计，但这不是新增必交文件。

## 作答方式

每套在自己的 `schema.sql` 中编写一组建表语句，实现官方需求，并能表示全部官方样例。表数、表名、列名、键、数据类型和约束实现由你设计；原题没有指定这些 SQL 标识符，也没有指定查询输出别名。

每份题目区分三类内容：

- **官方要求**：必须保留的业务信息和关系，以及原题样例。
- **本地澄清**：解释单位、时间和样例含义，不冒充额外官方限制。
- **AI 拟题**：为开放设计指定最小验收情境、边界和输出，便于开始及复核；不指定唯一 schema。固定英文输出名仅用于这些本地检查报告，可以用查询别名实现。

按题目检查能否表示数据与正确找回关系；同样能满足要求的不同设计都可以。官方提出要考虑充分规范化，即尽量避免把相同事实重复存储、把多个值挤在一个字段中；本目录不给出表拆分答案。

## 使用方式（Usage）

以 ATL 为例，从项目根目录进入：

```sh
cd sql-exercise/cs50-sql/week-2/psets/atl
sqlite3 atl.db
```

在 SQLite 提示符中运行：

```sql
PRAGMA foreign_keys = ON;
```

然后使用 SQLite 的点命令：

```text
.bail on
.read schema.sql
.tables
.schema
```

`sqlite3 atl.db` 打开或创建数据库；`.read` 才执行作答中的建表语句。外键检查需要对每次连接显式开启，不能仅凭写了 `REFERENCES` 就认定关联数据已受检查。

Connect 和 Donuts 分别在对应目录打开 `connect.db`、`donuts.db`。不要把其他周的课堂库或作业库当成本周起点。

修改设计后，应在**新的临时空库**上重建，避免旧表干扰。例如在每套题的目录中执行：

```sh
sqlite3 -bail :memory: 'PRAGMA foreign_keys = ON;' '.read schema.sql' '.schema'
```

该命令关闭后数据库消失，适合检查建表是否报错。空文件执行成功只说明尚未编写内容，不能算完成。官方也提示可以用 `DROP TABLE tablename` 删除表；有数据时先备份，删除多个关联表时留意依赖关系。

## 自测（How to Test）

1. 在空库运行完整 `schema.sql`，确认表与约束实际建立。
2. 在临时库中自行写入各套官方样例；本周考查设计，少量写入语句可作为验证工具。
3. 按各 README 的 AI 拟题检查找回的数据、数量及边界。样例写入和验证查询可留在 `/tmp`，不需要预填进 `schema.sql`。
4. 检查关系是否有歧义，字段是否缺失，以及同一事实是否被不必要地重复存储。

SQLite 中可运行以下完整性检查：

```sql
PRAGMA foreign_key_check;
PRAGMA integrity_check;
```

第一条正常时无结果，第二条正常时返回一行 `ok`。这两条不能证明业务设计完整；例如完全没有建表时也可能通过。各套的预期行列数只适用于**指定的本地验证情境**，不是官方统一答案。

可使用本地 `sqlite3` 或可视化客户端自测，上述命令是可选方式。完成后告知练习名称，再检查设计；意见直接在对话中反馈，不创建独立检查记录。

## 来源与校验

原题全文及许可核对日期：2026-10-22。原文缓存、页面 SHA-256、空白作答文件的初始校验值、官方章节覆盖和开放项扫描记录见 [sources.json](sources.json)。页面没有实际 distribution 链接，因此清单将下载资源记为无，而不是推测 CDN 地址。

三份 `schema.sql` 初始均为 0 字节，不是下载所得的官方模板；开始作答后其校验值会正常变化。本地数据库、压缩包和临时输出由 [.gitignore](.gitignore) 忽略。无需恢复旧周那样的数据库下载，丢失测试库时从自己的 schema 重建。

本目录只准备资料，不表示学习者已完成作业或掌握知识。完整学习约定见根目录[规范](../../../../规范.md)，确认进度见[学习背景](../../../../学习背景.md)。

## 来源与致谢（Acknowledgements）

题目来自 CS50 / Harvard University；中文根据三套完整原题整理，并非官方译文。在线工作区的检查、提交流程改为本地练习方式；AI 验收情境另行标明。

课程内容及中文改编依照[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。官方页面的装饰图片未复制到本地；各题保留相关署名与背景来源。
