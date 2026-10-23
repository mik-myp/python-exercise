# 赛季数据：同年配对与成本

本套为 **AI 原创中文练习**，共 8 题；情境、固定数据和题目均为原创，不是官方 Psets 翻译。运动员每年的表现与薪酬分开记录。需要先把同一人的同一年配成一行，再比较总量或单位成本；名字不唯一，跨年数字不能混用。

## 建库与运行

每套题组使用各自目录内的独立 `practice.db`，不要共用其他套或官方 Psets 的数据库。先在仓库根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/practice/05-season-stats
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
```

`setup.sql` 是已给定的建表和插入数据脚手架，不要求学习者设计表或先学写入语句。**再次运行会删除并重建本题组同名表、重置固定数据；不会改动任何 `.sql` 作答文件。** 请只在本题组独立练习库运行。

先阅读下方结构及逐题要求，再在对应编号文件的空白处作答。每题通常一条查询；01-library 第 1 题与 02-course-enrollment 第 1 题分别要求两条独立对照查询，其余题一条即可。当前套的例外以逐题正文为准。

运行已写好的答案，例如第 1 题（两条对照时会连续显示两个结果）：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

查看输入表结构可以运行：

```sh
sqlite3 -bail practice.db '.schema'
```

使用交互终端时，每个新连接先执行 `PRAGMA foreign_keys = ON;`。上方 setup/self-test 已各自启用外键。无需 check50 或 submit50。

## 数据字典与关系

players 分别与 performance、salaries 构成一对多关系；后两表各自按 (player_id, year) 唯一，但不保证互相都有同年行。外键 player_id 不可空，薪酬未知与缺少薪酬行是两种事实。

不同表的同名字段需按所属表区分，以数字 ID 表示对象身份；查询输出可以包含重名行，不能仅因显示名称相同便合并对象。未指定的额外条件不要自行添加。表中未专门说明可空的列均不可空（主键 ID 作为身份不得缺失）；主键及外键已由脚手架给定。

### `players`

`id`：运动员身份；`name`：显示姓名，允许重名。

固定规模：7 行、2 列。

### `performance`

`player_id`、`year` 合起来唯一；`games`：出场数，正整数；`goals`：进球数，0 表示确实未进球；`assists`：助攻数，NULL 表示未知，与 0 不同。年份仅有 2023、2024。

固定规模：11 行、5 列。

### `salaries`

`player_id`、`year` 合起来唯一；`amount`：该年薪酬，单位万元，存整数；NULL 表示有记录但金额未知。没有该年行则为没有记录，不能拿其他年份代替。年份仅有 2023、2024。

固定规模：12 行、3 列。

## 作答要求

本题组每题一条查询。下列每题已说明一行的含义、输出列及顺序、边界与排序；无需使用 CTE、窗口函数、视图或 ORM。成本题的舍入规则以题目为准，数值无需格式化成带尾随零的文本。

### 第 1 题：同人同年的配对明细

仅考虑 year 为 2023 或 2024，列出同时有 performance 与 salaries 记录的运动员赛季。每行代表一个 player_id 与 year 的组合，必须同时按身份和年份配对；不能用姓名匹配。列依次为 players.id AS player_id、name AS player_name、performance.year AS year、goals、salaries.amount AS salary。amount 为 NULL 仍保留，因为记录存在；缺任何一侧记录的不出现，0 goals 保留，assists 是否 NULL 不影响。先按 player_id，再按 year 升序，无数量上限。

作答文件：[1.sql](1.sql)。

### 第 2 题：指定赛季的最高进球数

只依据 performance.year = 2023 的表现，找出进球数达到该年全体最高值的所有运动员，保留全部并列；其他年份的更高进球数无关。每行代表一名运动员，列依次为 players.id AS player_id、name AS player_name、goals。是否有薪酬、amount 或 assists 是否 NULL 都不能影响入选。按 player_id 升序，无数量上限。

作答文件：[2.sql](2.sql)。

### 第 3 题：2023 单位进球成本

对 2023 年同时有表现与已知薪酬、且 goals > 0 的运动员，计算该年 amount 除以 goals 的实数成本，单位万元/球；不能做整数截断。每行一名运动员，列依次为 players.id AS player_id、name AS player_name、单位成本 AS cost_per_goal（四舍五入 2 位小数）。无薪酬、NULL amount、0 goals 排除，assists 是否 NULL 不影响。先按未舍入成本升序，再按 player_id 升序，无数量上限；展示值保留 2 位小数的数值精度，无需补尾随零。

作答文件：[3.sql](3.sql)。

### 第 4 题：有表现但薪酬不明

找出有 performance.year = 2024 的表现记录，但同年没有 salaries 记录、或同年 salaries.amount 为 NULL 的运动员。每行代表一名运动员，两种未知情况均应保留。列依次为 players.id AS player_id、name AS player_name、goals、同年 amount AS salary（未知时显示 NULL）。0 goals 不排除，assists 不影响；其他年的薪酬不能补用。按 player_id 升序，无数量上限。

作答文件：[4.sql](4.sql)。

### 第 5 题：薪酬记录与已知金额

仅对 salaries 表中 year 为 2023 或 2024 的行分年统计，不要求该人有 performance。每行代表一个年份，列依次为 year、薪酬记录数 AS salary_record_count、非 NULL amount 的记录数 AS known_salary_count、已知金额平均值 AS average_salary（万元，四舍五入 2 位小数）。NULL amount 计入记录数但不计已知数和平均值；没有薪酬行的人不计该年记录；同名不合并。按 year 升序，无数量上限。

作答文件：[5.sql](5.sql)。

### 第 6 题：两年各自前二的共同身份

分别建立 2023 年与 2024 年的单位进球成本前 2 名名单，再找出两份名单中共同的运动员。每年仅纳入同年表现及薪酬都有记录、amount 非 NULL、goals > 0 的人；成本为实数 amount/goals。每份名单先按未舍入成本升序，再按 player_id 升序，严格取 2 人，成本并列时也按 ID 截到 2 人。最终每行一名运动员，集合比较 player_id，不能比较姓名或把不同年份成本也当作身份。列依次为 players.id AS player_id、name AS player_name；按 player_id 升序。assists 不影响，最终不显示成本，无额外数量上限。

作答文件：[6.sql](6.sql)。

### 第 7 题：同一个人的进球增长

找出同时有 2023、2024 两年 performance 且 2024 goals 严格大于 2023 goals 的运动员。每行代表一个 player_id，必须比较同一个人的两条记录，不按同名合并；不要求 salaries。列依次为 players.id AS player_id、name AS player_name、2023 goals AS goals_2023、2024 goals AS goals_2024、两年进球差（2024 减 2023）AS goal_increase。缺一年排除，0 goals 可参与，NULL assists 不影响。先按 goal_increase 降序，再按 player_id 升序，无数量上限。

作答文件：[7.sql](7.sql)。

### 第 8 题：每年最低成本的全部并列者

分别在 2023、2024 年寻找单位进球成本最低的所有运动员。候选必须有同年 performance 和 salaries、amount 非 NULL、goals > 0；按实数 amount/goals 的未舍入值决定最低及是否并列。每行代表一个年份与一个 player_id 的组合，同一人两年都最低可以有两行，同名不同 ID 不合并。列依次为 year、players.id AS player_id、name AS player_name、成本 AS cost_per_goal（万元/球，四舍五入 2 位小数，无需补尾随零）。排除无记录、NULL amount 及 0 goals；assists 不影响。先按 year，再按 player_id 升序，保留所有并列，不限人数。

作答文件：[8.sql](8.sql)。

## 输入自测与结果规模

`self-test.sql` 可独立运行且可重复运行，不依赖先运行其他检查脚本。**它不能判题**：只验证输入库结构、固定行数、空值数量、数据库与外键完整性，不读取 `1.sql`～`8.sql`，也不包含题目答案查询。成功时首个结果为 `ok|19`（`input_check|passed_checks`），随后逐表输出 `table_name|expected_columns|expected_rows|actual_rows`。失败会触发约束错误或 SQL 错误；`-bail` 让命令立即停止，应先核对当前路径、练习库和 setup。

| 表 | expected_columns | expected_rows | actual_rows（完整输入库） |
|---|---:|---:|---:|
| `players` | 2 | 7 | 7 |
| `performance` | 5 | 11 | 11 |
| `salaries` | 3 | 12 | 12 |

以下仅为固定数据上经本地验证的预计结果规模，不是答案；同样行列数不能证明正确。完整结果、列名、重复次数和必要排序仍需检查。两条对照查询分别列出规模。

| 题号 | 预计行数 | 预计列数 |
|---|---:|---:|
| 1 | 10 | 5 |
| 2 | 2 | 3 |
| 3 | 4 | 3 |
| 4 | 2 | 4 |
| 5 | 2 | 4 |
| 6 | 2 | 2 |
| 7 | 2 | 5 |
| 8 | 3 | 4 |

## 检查与继续练习

可以每天只写少量题，也可以按题号请求检查。当前套按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套；可选优化建议不阻止通过。检查意见直接在对话反馈，AI 不覆盖你的作答、不生成 review.md。需要帮助时先给思路与提示，不提前解答。

## 知识范围与来源

知识对齐 [CS50 SQL Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/) 的关系、子查询、JOIN、集合与分组，并衔接 Week 0 的筛选、聚合与排序。官方课程归 CS50 / Harvard University；本题组未复制官方题目或数据。建表、插入固定数据及自测断言仅是运行脚手架。
