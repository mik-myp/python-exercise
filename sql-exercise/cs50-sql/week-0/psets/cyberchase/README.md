# Cyberchase：动画剧集查询

最近更新：2026-12-02

[官方题目](https://cs50.harvard.edu/sql/psets/0/cyberchase/) · [Week 0 练习入口](../README.md)

## 问题背景

欢迎来到 Cyberspace（网络空间）！*Cyberchase* 是美国公共广播电视公司 Public Broadcasting Service（PBS）自 2002 年起播出的儿童数学教育动画。主角 Jackie、Matt、Inez 与电子鸟（cybird）Digit 一起阻止 Hacker 企图控制 Cyberspace、侵害 Motherboard 的阴谋，并在冒险中运用数学与科学解决问题。

本套为 Week 0 **必做练习**（共 13 题），使用 `cyberchase.db` 中的 `"episodes"` 表，帮助 PBS 查询每集动画的季次、播出日期、知识主题与制作编号。

## 数据库与文件

| 文件 | 说明 |
|---|---|
| `cyberchase.db`（[缺失时恢复](../README.md#下载与数据库恢复)） | 官方剧集数据库 |
| `1.sql`～`13.sql` | 对应第 1～13 题的作答文件 |
| [schema.sql](schema.sql) | 导出的表结构，供查阅，无需重复建表 |

需单独重新下载原始资料时，可使用[官方随题压缩包](https://cdn.cs50.net/sql/2024/x/psets/0/cyberchase.zip)（注意备份已有作答）。

## 表结构

`cyberchase.db` 仅有一张表 `"episodes"`，每行代表一集动画，无需多表关联。

> **注意**：数据库文件名为 `cyberchase.db`，查询时使用的表名为 `"episodes"`。

| 字段 | 含义 |
|---|---|
| `"id"` | 每集记录的唯一编号（主键） |
| `"season"` | 所属季编号，例如 `1` 表示第 1 季 |
| `"episode_in_season"` | 该集在本季内的序号，例如 `1` 表示本季第 1 集 |
| `"title"` | 剧集标题，查询时保留原始英文拼写与标点 |
| `"topic"` | 讲解的知识主题，如 `Fractions`（分数）；未记录时为 `NULL` |
| `"air_date"` | 播出日期，格式为 `YYYY-MM-DD` |
| `"production_code"` | PBS 内部制作编号，如 `CYB001`（区别于记录编号和季内序号） |

## 题目要求

每题在对应编号 `.sql` 文件中写一条完整 SQL 查询并以分号结尾。不要硬编码 `"id"`，只返回题目要求的列；仅在明确要求排序时限定行顺序。

### [1.sql](1.sql)

列出 Cyberchase 最初一季（第 1 季）的全部剧集标题。

- 筛选：`"season"` 为 `1`。
- 输出：仅返回 `"title"`。

### [2.sql](2.sql)

找出每一季的第 1 集，列出所属季编号与标题。

- 筛选：`"episode_in_season"` 为 `1`。
- 输出：依次返回 `"season"`、`"title"`。

### [3.sql](3.sql)

查找标题为 `Hackerized!` 的剧集的制作编号。

- 筛选：`"title"` 为 `Hackerized!`（保留末尾感叹号）。
- 输出：仅返回 `"production_code"`。

### [4.sql](4.sql)

找出尚未记录知识主题的剧集，列出它们的标题。

- 筛选：`"topic"` 为 `NULL`。
- 输出：仅返回 `"title"`。

### [5.sql](5.sql)

查找在 2004 年 12 月 31 日播出的节日主题剧集的标题。

- 筛选：`"air_date"` 为 `2004-12-31`（题目已给出准确日期，无需按节日名猜测）。
- 输出：仅返回 `"title"`。

### [6.sql](6.sql)

第 6 季主要在 2008 年播出，但有几集在 2007 年提前播出。列出这些提前播出的剧集标题。

- 筛选：`"season"` 为 `6`，且 `"air_date"` 在 **2007-01-01 至 2007-12-31** 之间（两端均包含）。
- 输出：仅返回 `"title"`。

### [7.sql](7.sql)

列出所有讲解数学“分数”主题的剧集的标题和知识主题。

- 筛选：`"topic"` 包含 `Fractions`（涵盖 `Equivalent Fractions` 等包含该词的完整短语）。
- 输出：依次返回 `"title"`、`"topic"`。

### [8.sql](8.sql)

统计 **2018-01-01 至 2023-12-31** 播出的剧集数量。

- 筛选：依据 `"air_date"`，两端均包含，覆盖 2018～2023 六个完整年份。
- 输出：仅返回剧集数量。

> **提示**：原题的“最近六年”固定指 2018～2023 年，不随当前日期变动。官方提示：`BETWEEN` 同样适用于日期，例如 `BETWEEN '2000-01-01' AND '2000-12-31'`。

### [9.sql](9.sql)

统计 Cyberchase 最初六年（**2002-01-01 至 2007-12-31**）播出的剧集数量。

- 筛选：依据 `"air_date"`，两端均包含，覆盖 2002～2007 六个完整年份。
- 输出：仅返回剧集数量。

### [10.sql](10.sql)

列出所有剧集的记录编号、标题和制作编号，按制作编号从早到晚排列。

- 输出：依次返回 `"id"`、`"title"`、`"production_code"`。
- 排序：按 `"production_code"` 升序（如 `CYB001` 在 `CYB002` 之前）。

### [11.sql](11.sql)

列出第 5 季所有剧集的标题，按标题字母倒序排列。

- 筛选：`"season"` 为 `5`。
- 输出：仅返回 `"title"`。
- 排序：按 `"title"` 降序。

### [12.sql](12.sql)

统计数据库中有多少个不同的剧集标题。

- 统计对象：去重后的 `"title"`。
- 输出：仅返回不同标题的数量。

### [13.sql](13.sql)

官方原题为开放探索题：自选一个问题并用一条 SQL 查询回答，要求包含 `WHERE` 并搭配 `AND` 或 `OR`。

本地使用下方[第 13 题：AI 拟题](#第-13-题ai-拟题)（保留已确认的“仅 2018 年或 2023 年”版本）。

### 第 13 题：AI 拟题

查询**仅在 2018 年或 2023 年播出，且已记录知识主题**的剧集。

- 日期范围：`2018-01-01` 至 `2018-12-31`，或 `2023-01-01` 至 `2023-12-31`（各区间起止日均包含，**排除 2019～2022 年**）。
- 主题条件：`"topic"` 不为 `NULL`。
- 输出：依次返回 `"title"`、`"topic"`、`"air_date"`。
- 排序：按 `"air_date"` 升序，同一天播出的再按 `"title"` 升序。
- 语法要求：保留官方要求，使用 `WHERE` 搭配 `AND` 或 `OR`。

> **说明**：本题条件、输出与排序为本地 AI 拟定（区别于早期曾用过的 2018～2023 连续区间草稿，当前以离散两年版本为准）。

### 可选挑战

以下为官方附加思考题，可能需要后续章节知识，不计入 1～13 题必做范围：

- 查询美国节日季（12 月）播出的所有剧集，只输出 `"title"`（官方建议尝试比 `LIKE` 更合适的方法）。
- 查询每年 PBS 最早播出 Cyberchase 剧集的月与日，输出两列：年份、该年最早播出日期的月和日。

## 本地运行

进入本目录后以只读模式打开数据库：

```sh
cd sql-exercise/cs50-sql/week-0/psets/cyberchase
sqlite3 -readonly cyberchase.db
```

在 `sqlite>` 提示符中运行作答文件（将 `1.sql` 换为对应题号）：

```text
.headers on
.mode column
.read 1.sql
.quit
```

或直接在终端导出结果以便查看与计数：

```sh
sqlite3 -readonly cyberchase.db < 1.sql > output.txt
```

## 自测参考

下表第 1～12 题为官方随题数据库预期规模；第 13 题为当前本地 AI 拟题的验证结果。

| 文件 | 预期列数 | 预期数据行数 |
|---|---|---|
| `1.sql` | 1 | 26 |
| `2.sql` | 2 | 14 |
| `3.sql` | 1 | 1 |
| `4.sql` | 1 | 26 |
| `5.sql` | 1 | 1 |
| `6.sql` | 1 | 2 |
| `7.sql` | 2 | 6 |
| `8.sql` | 1 | 1 |
| `9.sql` | 1 | 1 |
| `10.sql` | 3 | 140 |
| `11.sql` | 1 | 10 |
| `12.sql` | 1 | 1 |
| `13.sql`（当前版本） | 3 | 5 |

> **提示**：行数不含表头；计数查询返回 1 行不代表统计结果为 `1`。行列数一致仅作辅助核对，仍需检查条件、列顺序与排序（尤其注意区分第 8 题连续六年与第 13 题离散两年）。

## 来源与许可

- 原题与随题资料来自 CS50 SQL / Harvard University：[Cyberchase 官方题目](https://cs50.harvard.edu/sql/psets/0/cyberchase/)。
- 官方注明剧集数据来源于 Wikipedia：[List of Cyberchase episodes](https://en.wikipedia.org/wiki/List_of_Cyberchase_episodes)。
- 课程题目遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可，本中文译写版本采用相同许可。
