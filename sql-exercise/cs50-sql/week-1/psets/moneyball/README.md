# Moneyball：棒球球员的表现与薪资

[官方题目](https://cs50.harvard.edu/sql/psets/1/moneyball/) · [Week 1 练习入口](../README.md)

## 问题背景

故事发生在 2001 年。你受雇帮助奥克兰运动家队（Oakland Athletics，简称 A's）在紧张预算下招募球员：既缺明星球员又缺资金，需要借助 SQL 从球员表现与薪资数据中挖掘被低估的价值。

本练习基于 `moneyball.db`，包含截至 2001 年的美国职业棒球大联盟（MLB）球员、球队、薪资与比赛表现数据，共 12 道固定题。题中的“今年”“这个赛季”均指 **2001 年**；“历年”“有史以来”均限于本库历史记录。

## 数据库与文件

- `moneyball.db`：随题数据库，查询时保持只读。
- `1.sql`～`12.sql`：各题作答文件，每个文件写一条查询。
- [schema.sql](schema.sql)：导出的建表语句，仅供查阅，无需执行。

从项目根目录进入本目录并打开只读连接：

```sh
cd sql-exercise/cs50-sql/week-1/psets/moneyball
sqlite3 -readonly moneyball.db
```

## 表结构

```mermaid
flowchart LR
    SP["salaries.player_id"] --> P["players.id"]
    PP["performances.player_id"] --> P
    ST["salaries.team_id"] --> T["teams.id"]
    PT["performances.team_id"] --> T
```

> **注意**：`salaries` 与 `performances` 相互独立，同一球员在同一年可能有多条记录，也不是每名历史球员都有薪资记录。本库球员/球队编号与 Week 0 的 `players.db` 无关。

### `players`（球员）

| 字段 | 含义 |
|---|---|
| `id` | 球员编号 |
| `first_name` | 球员的名 |
| `last_name` | 球员的姓 |
| `bats` | 击球方式：`R` 右打、`L` 左打；本地数据另含 `B`（左右均可） |
| `throws` | 投球惯用手：`R` 右手、`L` 左手 |
| `weight` | 体重（磅） |
| `height` | 身高（英寸） |
| `debut` | MLB 首次出场日期（`YYYY-MM-DD`） |
| `final_game` | MLB 最后出场日期（`YYYY-MM-DD`） |
| `birth_year` / `birth_month` / `birth_day` | 出生年、月、日（整数） |
| `birth_city` / `birth_state` / `birth_country` | 出生城市、州/地区、国家 |

### `teams`（球队）

| 字段 | 含义 |
|---|---|
| `id` | 球队编号 |
| `year` | 球队建队年份（含历史同名球队；**不是**薪资或比赛表现的赛季） |
| `name` | 球队名称 |
| `park` | 现在或过去的主场球场名称 |

查询某年的薪资或比赛表现时，务必使用 `salaries.year` 或 `performances.year`。

### `performances`（比赛表现）

每条记录对应某球员在某年为某支球队效力时的单季统计（非职业生涯总数）。

| 字段 | 含义 |
|---|---|
| `id` | 表现记录编号 |
| `player_id` | 球员编号，对应 `players.id` |
| `team_id` | 效力球队编号，对应 `teams.id` |
| `year` | 比赛表现年份 |
| `G` | 出赛场数 |
| `AB` | 打数（符合棒球定义的打击机会，不等同于全部上场次数） |
| `H` | 安打数（含一垒、二垒、三垒安打和本垒打） |
| `2B` | 二垒安打数 |
| `3B` | 三垒安打数 |
| `HR` | 本垒打数 |
| `RBI` | 打点（促成队友或自己得分的统计，不等同于本人跑回本垒得分数） |
| `SB` | 盗垒成功次数 |

### `salaries`（薪资）

| 字段 | 含义 |
|---|---|
| `id` | 薪资记录编号 |
| `player_id` | 球员编号，对应 `players.id` |
| `team_id` | 支付薪资的球队编号，对应 `teams.id` |
| `year` | 支付薪资年份 |
| `salary` | 薪资金额（美元，未按通胀调整） |

## 题目要求

每个编号 SQL 文件只写一条查询，只输出要求的列。通过姓名、出生年份等线索确定目标，不要写死编号；英文别名保持原有大小写与空格，未要求排序的题目不额外增加排序。

### [1.sql](1.sql)

先了解平均球员薪资随年份的变化。查询每一年的平均球员薪资。

- 依次输出年份、平均薪资（共 2 列）。
- 平均薪资四舍五入到小数点后 2 位，列名为 `average salary`。
- 按年份降序。

### [2.sql](2.sql)

总经理想知道是否应该交换可能即将退役的明星 Cal Ripken Jr.。查询 Cal Ripken Jr. 的历年薪资。

- 数据库中 `first_name = 'Cal'`、`last_name = 'Ripken'`（姓氏不含 `Jr.`）。
- 依次输出年份、薪资（共 2 列），按年份降序。

### [3.sql](3.sql)

球队需要强力本垒打手，多次获得 Silver Slugger（银棒奖）和 Gold Glove（金手套奖）的 Ken Griffey Jr. 是潜在人选。查询他的历年本垒打记录。

- 数据库中 `first_name = 'Ken'`、`last_name = 'Griffey'`（不含 `Jr.`）。
- 存在同名球员，目标球员的 `birth_year = 1969`。
- 依次输出年份、本垒打数 `HR`（共 2 列），按年份降序。

### [4.sql](4.sql)

预算有限，总经理想了解哪些球员可以低薪签下。查询 2001 年薪资最低的 50 名球员。

- 使用 2001 年的薪资记录，依次输出名、姓、薪资（共 3 列）。
- 先按薪资升序；薪资相同依次按名、姓升序；仍相同时按球员编号升序。
- 只返回前 50 行。

### [5.sql](5.sql)

回顾传奇球员 Satchel Paige 的生涯：查询他曾效力过的所有球队。

- `first_name = 'Satchel'`、`last_name = 'Paige'`。
- 依据 `performances` 确认效力关系（不限于 2001 年，不能只查 `salaries`）。
- 只输出球队名称（共 1 列），同一支球队只列一次。

### [6.sql](6.sql)

哪些球队可能成为 A's 在 2001 年的主要竞争对手？查询 2001 年总安打数最高的 5 支球队。

- 根据 2001 年 `performances`，汇总每支球队所有球员的 `H`。
- 依次输出球队名称、总安打数（共 2 列，总数列名为 `total hits`）。
- 按总安打数降序，只返回前 5 行。

### [7.sql](7.sql)

为避免签下预算无法负担的球员，查询全部历史薪资记录中曾获得最高薪资的球员。

- 比较单条年度薪资记录的 `salary`（非生涯累加，不限于 2001 年）。
- 依次输出名、姓（共 2 列）。

### [8.sql](8.sql)

如果签下 2001 年最出色的本垒打手，A's 需要支付多少薪资？查询 2001 年本垒打数最多的球员在 2001 年的薪资。

- 用 2001 年的 `performances` 比较 `HR`，再查同一球员 2001 年的薪资。
- 只输出薪资（共 1 列）。

### [9.sql](9.sql)

其他球队的薪资水平如何？查询 2001 年平均球员薪资最低的 5 支球队。

- 根据 2001 年的薪资记录计算各队平均薪资。
- 依次输出球队名称、平均薪资（共 2 列），四舍五入到小数点后 2 位，列名为 `average salary`。
- 按平均薪资升序，只返回前 5 行。

### [10.sql](10.sql)

总经理想要一份完整报告：列出球员姓名，以及每年的薪资和本垒打记录。

- 覆盖全部年份，保留能同时匹配到薪资与比赛表现的记录。
- 依次输出 `first_name`、`last_name`、`salary`、`HR`、`year`（共 5 列；球员编号仅用于排序，不输出）。
- 每行中的薪资和表现须属于**同一球员、同一年**；同年有多条记录时保留配对，不合并为年度总数，也不额外限制 `team_id` 相同。

排序规则（依次生效）：

1. 球员编号升序
2. 年份降序
3. 本垒打数 `HR` 降序
4. 薪资 `salary` 降序

> **说明**：原题正文和 Todd Zeile 例表使用 `HR, year` 顺序，首张例表则写为 `year, HR`；本地按已确认的 `first_name, last_name, salary, HR, year` 顺序。

原题展示的 Todd Zeile 同年多条记录示例：

| first_name | last_name | salary | HR | year |
|---|---|---|---|---|
| Todd | Zeile | 3700000 | 9 | 1995 |
| Todd | Zeile | 3700000 | 5 | 1995 |

官方思考题（无需新建 SQL 文件）：从数据库结构看，为什么 Todd Zeile 在 1995 年会有多条薪资记录与不同的本垒打数？（原文称“两份不同薪资”，但示例金额相同，可区分“不同记录”与“不同金额”。）

### [11.sql](11.sql)

球队需要能制造安打的球员。查询 2001 年每次安打成本最低的 10 名球员。

- 每次安打成本 = 2001 年薪资 ÷ 2001 年安打数 `H`（美元/次安打）；原题无舍入或整数/浮点除法要求。
- 依次输出名、姓、每次安打成本（共 3 列），成本列名为 `dollars per hit`（可用 `AS` 指定）。
- 排除 `H = 0` 的记录（SQLite 中除以 0 会得到 `NULL`）。
- 确保薪资与表现同属一名球员且年份均为 2001（官方简化假设：每名球员在 2001 年仅有一条相关薪资记录和一条表现记录）。
- 按成本升序，同成本依次按名、姓升序，只返回前 10 行。

### [12.sql](12.sql)

安打与打点（RBI）同样重要。查询同时进入 2001 年“每次安打成本最低前 10 名”和“每个打点成本最低前 10 名”的球员。

- 每次安打成本 = 2001 年薪资 ÷ 同年 `H`；每个打点成本 = 2001 年薪资 ÷ 同年 `RBI`。
- 分别选出两项成本的前 10 名，再取交集（不是合并名单，也不是比较安打数或打点数本身）。
- 匹配同一球员的 2001 年记录，各自排除分母为 `0` 的记录；沿用 2001 年每人单条记录的官方假设，无舍入要求。
- 依次输出名、姓（共 2 列），最终按球员编号升序（官方也接受按姓升序，本数据中顺序一致）。

> **本地约定**：安打成本前 10 名的同值排序沿用第 11 题；打点成本前 10 名原题未单独指定同值排序，本地统一按名、姓升序确定。

## 运行与自测

进入 SQLite 后执行单题：

```text
.headers on
.mode table
.read 1.sql
```

也可直接从终端运行或统计无表头行数：

```sh
sqlite3 -readonly -header -table moneyball.db < 1.sql
sqlite3 -readonly moneyball.db < 1.sql > output.txt && wc -l output.txt
```

以下预期规模来自官方说明（不含表头）：

| 文件 | 预期列数 | 预期行数 |
|---|---|---|
| `1.sql` | 2 | 17 |
| `2.sql` | 2 | 17 |
| `3.sql` | 2 | 13 |
| `4.sql` | 3 | 50 |
| `5.sql` | 1 | 3 |
| `6.sql` | 2 | 5 |
| `7.sql` | 2 | 1 |
| `8.sql` | 1 | 1 |
| `9.sql` | 2 | 5 |
| `10.sql` | 5 | 14915 |
| `11.sql` | 3 | 10 |
| `12.sql` | 2 | 6 |

第 10 题若行数不符，重点排查是否漏配年份、多加了球队相等条件，或提前聚合了多条记录。

## 来源与许可

本说明根据 CS50 / Harvard University 的 [Moneyball 官方题目](https://cs50.harvard.edu/sql/psets/1/moneyball/)与随题数据库整理。情境改编自 Michael Lewis 的《Moneyball: The Art of Winning an Unfair Game》；数据改编自 [Lahman Baseball Database](https://sabr.org/lahman-database/)，遵循 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)。课程题目及本中文改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，不替代数据自身许可。
