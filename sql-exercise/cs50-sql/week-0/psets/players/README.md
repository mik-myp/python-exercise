# Players：棒球球员查询

最近更新：2026-12-02

[官方题目](https://cs50.harvard.edu/sql/psets/0/players/) · [Week 0 练习入口](../README.md)

## 问题背景

棒球比赛由两支各 9 人的球队轮流攻防：进攻方击球跑垒得分，防守方接球传球使对手出局。MLB 是 **Major League Baseball（美国职业棒球大联盟）** 的缩写，做题无需事先了解棒球规则。

本套为 Week 0 **必做练习**（共 10 题），使用 `players.db` 中的 `"players"` 表，查询 1871～2023 年间出场过的 MLB 球员资料，包括出生地、击球与投球习惯、身高体重及首末场出场日期。

> **说明**：数据为固定历史快照，`"final_game"` 表示该资料记录的最后出场日期，并非实时更新的退役状态。

## 数据库与文件

| 文件 | 说明 |
|---|---|
| `players.db`（[缺失时恢复](../README.md#下载与数据库恢复)） | 官方球员数据库 |
| `1.sql`～`10.sql` | 对应第 1～10 题的作答文件 |
| [schema.sql](schema.sql) | 导出的表结构，供查阅，无需重复建表 |

操作命令见下方[本地运行](#本地运行)。

## 表结构

`players.db` 仅有一张表 `"players"`，每行记录一名球员，无需多表关联。

| 字段 | 含义 |
|---|---|
| `"id"` | 球员记录唯一编号（主键） |
| `"first_name"` | 名 |
| `"last_name"` | 姓 |
| `"bats"` | 击球方式：`R` 右打、`L` 左打、`B` 左右开弓 |
| `"throws"` | 投球惯用手：`R` 右投、`L` 左投（记录左右手，不是人名） |
| `"weight"` | 体重（磅） |
| `"height"` | 身高（英寸） |
| `"debut"` | MLB 首次出场日期，格式 `YYYY-MM-DD` |
| `"final_game"` | 资料记录的 MLB 最后出场日期，格式 `YYYY-MM-DD` |
| `"birth_year"` | 出生年份 |
| `"birth_month"` | 出生月份（整数） |
| `"birth_day"` | 出生日（整数） |
| `"birth_city"` | 出生城市 |
| `"birth_state"` | 出生州或地区，例如 `PA`（宾夕法尼亚州） |
| `"birth_country"` | 出生国家，美国记为 `USA` |

> **注意**：身高体重保持原始英寸与磅，无需换算。`"bats"` 与 `"throws"` 含义不同；本地数据中 `"throws"` 还包含 `S` 与 `NULL`，不能将非 `R` 一律视为 `L`。

## 题目要求

每题在对应编号 `.sql` 文件中写一条完整 SQL 查询并以分号结尾。不要硬编码 `"id"`，只返回要求的列；有排序要求时严格遵守，无要求时不额外限定顺序。

### [1.sql](1.sql)

查找 Jackie Robinson（杰基·罗宾逊）的出生地。

- 筛选：`"first_name"` 为 `Jackie`，`"last_name"` 为 `Robinson`。
- 输出：依次返回 `"birth_city"`、`"birth_state"`、`"birth_country"`。
- 原题使用 *hometown*（家乡），在表中对应出生地字段而非现居地。

### [2.sql](2.sql)

查找 Babe Ruth（贝比·鲁斯）使用哪一侧击球。

- 筛选：`"first_name"` 为 `Babe`，`"last_name"` 为 `Ruth`。
- 输出：仅返回 `"bats"`（保留原始编码）。

### [3.sql](3.sql)

查找首次出场日期 `"debut"` 缺失的球员记录。

- 筛选：`"debut"` 为 `NULL`（不是字符串 `'NULL'` 或空字符串）。
- 输出：仅返回 `"id"`。

### [4.sql](4.sql)

列出并非出生在美国的球员。

- 筛选：`"birth_country"` 不是 `USA`。
- 输出：依次返回 `"first_name"`、`"last_name"`。
- 排序：按 `"first_name"` 升序，名相同时按 `"last_name"` 升序。

### [5.sql](5.sql)

列出所有右打球员。

- 筛选：`"bats"` 为 `R`。
- 输出：依次返回 `"first_name"`、`"last_name"`。
- 排序：按 `"first_name"` 升序，名相同时按 `"last_name"` 升序。

### [6.sql](6.sql)

查找出生于宾夕法尼亚州匹兹堡的球员。

- 筛选：`"birth_city"` 为 `Pittsburgh` 且 `"birth_state"` 为 `PA`。
- 输出：依次返回 `"first_name"`、`"last_name"`、`"debut"`。
- 排序：按 `"debut"` 降序（从新到旧），再按 `"first_name"`、`"last_name"` 依次升序。

### [7.sql](7.sql)

统计以下两类打投组合的球员总数：

- 右打左投：`"bats"` 为 `R` 且 `"throws"` 为 `L`。
- 左打右投：`"bats"` 为 `L` 且 `"throws"` 为 `R`。

输出一个合并总数，不要分两行输出。

> **注意**：不能简单用 `"bats" != "throws"` 判断，因为 `"bats"` 中包含左右开弓的 `B`（以及可能的其他值），不属于这两类组合。

### [8.sql](8.sql)

计算在 **2000-01-01 及之后**首次出场的球员的平均身高和平均体重。

- 筛选：`"debut"` >= `2000-01-01`（包含当天，无结束日期上限）。
- 输出：依次返回平均 `"height"`、平均 `"weight"`，各自四舍五入到小数点后 2 位（保留英寸与磅）。
- 别名：两列必须精确命名为 `Average Height`、`Average Weight`。

### [9.sql](9.sql)

查找资料中记录的最后一场 MLB 比赛发生在 2022 年的球员。

- 筛选：`"final_game"` 在 **2022-01-01 至 2022-12-31** 之间（两端均包含）。
- 输出：依次返回 `"first_name"`、`"last_name"`。
- 排序：按 `"first_name"` 升序，名相同时按 `"last_name"` 升序。

### [10.sql](10.sql)

官方原题为开放探索题：自拟一个关于球员的问题并写出一条 SQL 查询，要求同时使用：

- `AS` 重命名至少一列；
- `WHERE` 设置至少一个条件；
- `ORDER BY` 按至少一列排序。

本地采用下方[第 10 题：AI 拟题](#第-10-题ai-拟题)，在 `10.sql` 中作答。

### 第 10 题：AI 拟题

找出在 **2000-01-01 至 2009-12-31 期间首次出场，且身高至少为 75 英寸**的球员，列出其中身高最高的 10 人。

- 筛选：`"debut"` 连续覆盖 2000～2009 年（起止两天均包含），且 `"height"` >= `75`。
- 输出：依次返回 `"first_name"`、`"last_name"`、`"height"`（重命名为 `Height (inches)`）、`"debut"`，不转换单位。
- 排序：按 `"height"` 降序，其次 `"debut"` 升序，仍相同时按 `"first_name"`、`"last_name"` 依次升序。
- 数量：仅返回前 10 行（可用 SQL 注释在文件头注明问题）。

### 可选挑战

官方附加挑战（可能用到后续章节知识，可暂时跳过）：用一条查询找出身高高于全体球员平均身高的球员。

- 输出：仅返回 `"first_name"`、`"last_name"`。
- 排序：按身高降序，身高相同时按 `"first_name"`、`"last_name"` 依次升序。

## 本地运行

进入本目录后以只读模式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-0/psets/players
sqlite3 -readonly players.db
```

在 `sqlite>` 提示符中查看结构并执行作答文件（`.read` 是 sqlite3 点命令，不要写进 `.sql` 文件）：

```text
.tables
.schema players
.headers on
.mode column
.read 1.sql
.quit
```

也可以直接在终端重定向导出结果（重复运行会覆盖 `output.txt`）：

```sh
sqlite3 -readonly players.db < 1.sql > output.txt
```

## 自测参考

第 1～9 题来自官方说明，第 10 题为本地 AI 拟题的验证结果。

| 作答文件 | 预期列数 | 预期数据行数 |
|---|---|---|
| [1.sql](1.sql) | 3 | 1 |
| [2.sql](2.sql) | 1 | 1 |
| [3.sql](3.sql) | 1 | 213 |
| [4.sql](4.sql) | 2 | 2814 |
| [5.sql](5.sql) | 2 | 12878 |
| [6.sql](6.sql) | 3 | 134 |
| [7.sql](7.sql) | 1 | 1 |
| [8.sql](8.sql) | 2 | 1 |
| [9.sql](9.sql) | 2 | 516 |
| [10.sql](10.sql) | 4 | 10（AI 拟题，本地验证） |

> **提示**：行数不含表头；聚合查询返回 1 行不代表统计值是 `1`。请同时核对筛选条件、别名、日期边界与排序。

## 来源与许可

- 原题与随题资料来自 [CS50 SQL / Harvard University：Players](https://cs50.harvard.edu/sql/psets/0/players/)，遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可，本中文译写版本采用相同许可。
- 官方注明球员数据改编自 Chadwick Baseball Bureau 的 `baseballdatabank`，采用 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 许可（课程许可不替代数据自身许可）。原 GitHub 仓库 `github.com/chadwickbureau/baseballdatabank` 于 2026-11-04 核对时已失效（404），可访问[数据提供方官网](https://www.chadwick-bureau.com/)了解来源。
