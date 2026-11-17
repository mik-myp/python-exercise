# Players：棒球球员查询

最近更新：2026-11-17

[官方题目](https://cs50.harvard.edu/sql/psets/0/players/) · [Week 0 练习入口](../README.md)

## 问题背景（Problem to Solve）

棒球比赛中，两支各有 9 名球员的队伍轮流进攻和防守：进攻方击球并跑垒，防守方接球、传球，争取让对方球员出局；进攻方球员完成跑垒即可得分。MLB 是 Major League Baseball（美国职业棒球大联盟）的缩写。

本套使用 `players.db` 中的 `"players"` 表，查询 1871～2023 年间参加过 MLB 比赛的球员资料，涉及出生地、击球方式、投球惯用手、身高体重，以及首次和最后出场日期。无需先掌握棒球规则即可作答。

这是 Week 0 的必做练习，共 10 题；第 10 题原为自由探索，本地已提供 AI 拟题。数据是固定的历史快照，`"final_game"` 表示这份资料记录的末场比赛日期，不是实时更新的职业生涯状态。

## 练习文件（Distribution Code）

本目录已准备好官方随题数据库和作答文件，无需重复下载或创建数据库。

| 文件 | 用途 |
|---|---|
| `players.db`（[缺失时恢复](../README.md#下载来源与数据库管理)） | 官方球员数据库，查询时使用 |
| `1.sql`～`10.sql` | 对应第 1～10 题的作答文件 |
| [schema.sql](schema.sql) | 从随题数据库导出的表结构，供查看，无需执行建表 |

在终端进入本目录后，运行 `sqlite3 -readonly players.db` 即可打开数据库。具体操作见下方[使用方法](#使用方法usage)。

## 数据库结构（Schema）

`players.db` 只有一张 `"players"` 表，每行记录一名球员，以 `"id"` 唯一标识；没有需要连接的其他表。

| 字段 | 中文含义 |
|---|---|
| `"id"` | 球员记录的唯一编号，即主键 |
| `"first_name"` | 名 |
| `"last_name"` | 姓 |
| `"bats"` | 击球方式：`R` 表示右打，`L` 表示左打，`B` 表示左右两侧均可击球 |
| `"throws"` | 投球惯用手：`R` 表示右手投球，`L` 表示左手投球；记录的是用哪只手，不是投手姓名 |
| `"weight"` | 体重，单位为磅 |
| `"height"` | 身高，单位为英寸 |
| `"debut"` | MLB 首次出场日期，格式为 `YYYY-MM-DD` |
| `"final_game"` | 资料中记录的 MLB 最后出场日期，格式为 `YYYY-MM-DD` |
| `"birth_year"` | 出生年份 |
| `"birth_month"` | 出生月份，以整数表示 |
| `"birth_day"` | 出生日期中的日，以整数表示 |
| `"birth_city"` | 出生城市 |
| `"birth_state"` | 出生州或地区，例如 `PA` 表示 Pennsylvania（宾夕法尼亚州） |
| `"birth_country"` | 出生国家，美国在本地数据中记为 `USA` |

身高和体重无需转换成公制单位。`"bats"` 与 `"throws"` 是不同字段，不可互相替代；本地数据的 `"throws"` 还存在 `S` 和缺失值，不能把所有非 `R` 值都视为 `L`。部分其他字段也可能缺失，第 3 题会用到这种情况。

## 作答要求（Specification）

每个编号文件只写一条完整 SQL 查询，以分号结束。只返回题目要求的列；题目规定排序时，遵守相应顺序。题目没有要求排序时，不额外规定顺序。不要根据某条记录碰巧对应的 `"id"` 写死答案，查询应在记录编号改变后仍能正确工作。

### [1.sql](1.sql) 〔L1〕

查找 Jackie Robinson（杰基·罗宾逊）的出生地。

- 姓名按字段原值匹配：`"first_name"` 为 `Jackie`，`"last_name"` 为 `Robinson`。
- 依次输出出生城市 `"birth_city"`、出生州 `"birth_state"`、出生国家 `"birth_country"`。
- 原文使用 hometown（家乡）一词；本题数据库以出生地字段表示，不是查询现居地。

### [2.sql](2.sql) 〔L1〕

查找 Babe Ruth（贝比·鲁斯）使用哪一侧击球。

- 姓名按字段原值匹配：`"first_name"` 为 `Babe`，`"last_name"` 为 `Ruth`。
- 只输出击球方式 `"bats"`，保留数据库中的编码，无需改写为中文。

### [3.sql](3.sql) 〔L2〕

查找首次出场日期 `"debut"` 缺失的球员记录。

- 只输出这些行的 `"id"`。
- 此处的缺失值指 `NULL`，不是字符串 `NULL` 或空字符串。

### [4.sql](4.sql) 〔L2〕

列出并非出生在美国的球员。

- 出生国家字段为 `"birth_country"`，美国对应的原始值是 `USA`。
- 依次输出名 `"first_name"`、姓 `"last_name"`。
- 按名的字母顺序升序；名相同时，按姓升序。

### [5.sql](5.sql) 〔L1〕

列出所有右打球员。

- 右打对应 `"bats"` 中的值 `R`；本题按击球方式筛选。
- 依次输出名 `"first_name"`、姓 `"last_name"`。
- 按名升序；名相同时，按姓升序。

### [6.sql](6.sql) 〔L2〕

查找出生于宾夕法尼亚州匹兹堡的球员。

- 同时匹配出生城市 `"birth_city"` 的值 `Pittsburgh` 与出生州 `"birth_state"` 的值 `PA`（Pennsylvania）。
- 依次输出名 `"first_name"`、姓 `"last_name"`、首次出场日期 `"debut"`。
- 先按首次出场日期从新到旧排序，再按名、姓依次升序。

### [7.sql](7.sql) 〔L3〕

统计以下两种打投组合的球员总数：

- 右打、左投：`"bats"` 为 `R`，且 `"throws"` 为 `L`。
- 左打、右投：`"bats"` 为 `L`，且 `"throws"` 为 `R`。

只输出一个总数，不按组合分别输出。**不能简单地将两个字段不相等视为符合条件**，因为 `"bats"` 中还有表示左右开弓的 `B`，并不属于上述两组。

### [8.sql](8.sql) 〔L3〕

计算在 **2000 年 1 月 1 日及之后**首次出场的球员的平均身高和平均体重。

- 按首次出场日期 `"debut"` 筛选，包含 `2000-01-01`，原题未规定结束日期。
- 依次输出 `"height"` 的平均值、`"weight"` 的平均值，各自四舍五入到小数点后 2 位。
- 两列分别命名为 `Average Height`、`Average Weight`，精确保留大小写和空格。
- 身高保持英寸，体重保持磅。

### [9.sql](9.sql) 〔L2〕

查找资料记录的最后一场 MLB 比赛发生在 2022 年的球员。

- 按 `"final_game"` 筛选，日期范围为 **2022 年 1 月 1 日至 2022 年 12 月 31 日，包含起止两天**。
- 只输出名 `"first_name"`、姓 `"last_name"`，按此顺序排列两列。
- 按名升序；名相同时，按姓升序。

### [10.sql](10.sql) 〔L3〕

官方要求自行提出一个关于球员的问题，并用一条 SQL 查询回答。查询必须：

- 使用 `AS` 重命名一列。
- 使用 `WHERE` 至少设置一个条件。
- 使用 `ORDER BY` 按至少一列排序。

本地采用下方已确认的[第 10 题：AI 拟题](#第-10-题ai-拟题)，在本题文件中完成。

### 第 10 题：AI 拟题

从 `"players"` 中找出在 **2000 年 1 月 1 日至 2009 年 12 月 31 日期间首次出场，且身高至少为 75 英寸**的球员，列出其中身高最高的 10 人。

- 日期是首次出场日期 `"debut"`，连续覆盖 2000～2009 年，包含起止两天；身高条件包含 75 英寸。
- 依次输出名 `"first_name"`、姓 `"last_name"`、身高 `"height"`、首次出场日期 `"debut"`；将身高列命名为 `Height (inches)`，不转换单位。
- 先按身高降序，再按首次出场日期升序；仍相同时，按名、姓依次升序。只返回前 10 行。

官方要求保留：使用 `AS` 重命名一列，使用 `WHERE` 至少设置一个条件，使用 `ORDER BY` 按至少一列排序。可以用 SQL 注释记录问题。

以上筛选条件、输出、排序和数量由 AI 拟定，并非官方固定题。已在本地数据库验证预期返回 **4 列、10 行**。请在 [10.sql](10.sql) 中自行完成查询。

### 可选挑战

如果已经比较熟悉本周内容，可以尝试用一条查询找出身高高于所有球员平均身高的球员。

- 只输出名 `"first_name"`、姓 `"last_name"`。
- 先按身高从高到低排序，身高相同时，再按名、姓依次升序。

这一挑战可能需要后续知识，可以暂时跳过。

## 使用方法（Usage）

在终端从仓库根目录进入本练习目录，并以只读方式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-0/psets/players
sqlite3 -readonly players.db
```

进入 `sqlite>` 提示符后，可以查看表与结构，再执行某个作答文件：

```text
.tables
.schema players
.headers on
.mode column
.read 1.sql
.quit
```

将 `.read 1.sql` 中的文件名换为要测试的编号文件。`.read` 是 sqlite3 命令，不要把它写进作答 SQL 文件。

也可以在本练习目录的终端中运行查询，将结果保存为文本，方便查看或统计行数：

```sh
sqlite3 -readonly players.db < 1.sql > output.txt
```

`output.txt` 只是本地自测输出；重复运行上述命令会覆盖该文件。

## 本地自测（How to Test）

使用本目录提供的 `players.db`，各题的预期结果规模如下。第 1～9 题来自官方说明，第 10 题是 AI 拟题的本地验证值。

| 作答文件 | 预期列数 | 预期行数 |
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

行数不包含只显示列名的表头；聚合结果的“1 行”是结果行数，不表示统计值为 1。行列数一致只能辅助检查，仍需核对筛选条件、输出列、别名、日期边界和排序。完成后可以通知 AI 读取作答文件检查，检查结果直接在对话中说明。

## 致谢与来源（Acknowledgements）

- 题目与官方练习文件来自 [CS50 SQL / Harvard University：Players](https://cs50.harvard.edu/sql/psets/0/players/)。本文按本地学习流程译写和整理，保留原题要求，并单独标明 AI 拟题。
- [CS50 官方题页](https://cs50.harvard.edu/sql/psets/0/players/)注明，球员数据取自并改编自 Chadwick Baseball Bureau 的 `baseballdatabank`，数据采用 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) 许可；课程许可不替代数据自身的许可。原始仓库 `github.com/chadwickbureau/baseballdatabank` 于 2026-11-04 核对时已失效（404），本练习不从其他镜像替代原始出处；官方课程数据库已按 `sources.json` 验证，可访问[数据提供方官网](https://www.chadwick-bureau.com/)了解来源。
- 课程题目资料采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可，本中文改编采用相同许可。
