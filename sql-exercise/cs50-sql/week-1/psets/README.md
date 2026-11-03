# CS50 SQL · Week 1 练习

[本周中文笔记](../notes/note.md) · [官方 Problem Set 1](https://cs50.harvard.edu/sql/psets/1/) · [Week 1 视频](https://cs50.harvard.edu/sql/weeks/1/) · [Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)

## 本周练习

本周主题是 Relating：通过表之间的关系查询数据，练习关联查询、子查询、分组与聚合。官方要求完成以下三套练习，没有二选一。

| 练习 | 内容 | 作答文件 | 中文题目 |
|---|---|---|---|
| Packages, Please | 根据客户线索和扫描记录调查 3 件失踪邮件或包裹 | `packages/log.sql`、`packages/answers.txt` | [开始调查](packages/README.md) |
| DESE | 马萨诸塞州的学校、学区、支出、毕业率与教师评价，共 13 题 | `dese/1.sql`～`13.sql` | [查看题目](dese/README.md) |
| Moneyball | 棒球球员、球队、薪资与比赛表现，共 12 题 | `moneyball/1.sql`～`12.sql` | [查看题目](moneyball/README.md) |

## 档位与三层验收（M1 重建）

每题档位标在题号后（L1 复现 → L2 单点判断 → L3 方法选择 → L4 组合应用，定义见[规范](../../../../规范.md)）。档位标注只说明每题认知负担，不改变官方题目顺序与内容。Packages 是多步调查（`log.sql` 记录查询过程 + `answers.txt` 填结论），不套单题档位，整体按 L3～L4。

| 练习 | 档位分布 |
|---|---|
| Packages | 多步调查，L3～L4 |
| DESE | Q1～Q8、Q10、Q11 L2；Q9、Q12 L3；Q13 L4 |
| Moneyball | Q1 L1；Q2～Q4、Q10 L2；Q5～Q9、Q11 L3；Q12 L4 |

**三层验收**：每套必须同时满足 ① 答案与结果正确；② 能说清“结果中的一行是什么”和选法理由；③ 隔一段时间能独立重做同型题。只答对答案或依赖提示完成记为“待复查”，不计入通过。旧作答已归档至 [`../../archive-2026-10/week-1/psets/`](../../archive-2026-10/week-1/psets/)，编号 SQL 文件与 `answers.txt` 为空白作答，从头填写。

每套目录均已放入官方数据库、作答模板、中文 `README.md` 和导出的 `schema.sql`。`schema.sql` 用于查看表结构，不是作答文件，也无需执行建表。

继续按“视频 → AI 撰写复习讲义、学习者复查并亲手运行 → 复习 → 当周官方 Psets → 额外持续练习”的顺序学习。资料已准备不代表已经学习或完成作业。课堂概念与示例见[本周笔记](../notes/note.md)，作业答案由学习者自行完成。

## 题目文档的阅读方式

每套 README 沿用官方题目的主要顺序：背景、练习文件、数据库结构、逐题要求、使用方式、自测和致谢。每题的任务、输出、排序等要求分开写明，结果行列数集中在自测部分，便于边读边练习。

题目中的英文姓名、地址、作品标题、关键词、类型值、列名和指定别名保留原文，中文帮助理解；用于 SQL 比较的字符串应使用实际英文值。调查题仅保留客户提供的英文线索，不把尚待查明的完整物品名或目的地补成答案。官方要求、本地澄清和 AI 拟题分别标明，已确认的题目变体继续保留。这一整理方式适用于已准备与以后各周的练习。

## 可选：使用 sqlite3 自测

也可使用可视化 SQLite 客户端。若选择命令行，从项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/psets/dese
sqlite3 -readonly dese.db
```

进入 SQLite 后：

```text
.headers on
.mode column
.tables
.schema schools
.read 1.sql
.quit
```

编辑器中保存 SQL 后，再运行 `.read` 执行。Packages 改为 `.read log.sql`；每次会依次运行日志中已有的查询，留意各条查询的结果。三个数据库相互独立，切换练习时需打开相应的数据库文件。

也可以在对应练习目录下直接运行：

```sh
sqlite3 -readonly -header -column dese.db < 1.sql
```

结果较多时导出到临时文本文件：

```sh
sqlite3 -readonly dese.db < 1.sql > output.txt
wc -l output.txt
```

该计数仅适用于每条结果恰好占一行文本的查询，不包含表头。结果行列数一致只能辅助自测，还要检查内容和排序。空白作答文件没有输出，属于尚未作答。

## 作答与检查约定

- DESE 和 Moneyball 每个编号文件写一条完整查询，只输出要求的列。不要把查到的某个 `id` 写死为答案，应根据题目提供的姓名、年份等信息确定目标。
- Packages 需要保留多步调查过程：在 `log.sql` 中记录查询及用途，在 `answers.txt` 原有问题后填写结论。不要套用“一题一条 SQL”的规则。
- 题目中的英文姓名、地址、类型值和输出别名均保留原样。中文用于理解题意，字符串匹配仍以数据库的实际值为准。
- 本周全部题目已扫描：DESE 第 13 题是自选问题，已提供[具体 AI 拟题](dese/README.md#第-13-题ai-拟题)；Packages 三个案件和 Moneyball 的 12 题都有明确问题，无需自行拟题。
- 可使用本地 `sqlite3` 或可视化客户端自测。完成后告诉 AI 练习名称和题号，再检查查询、完整结果、排序、空值和边界。检查结论直接在对话中反馈，不生成独立检查记录文档。

完整约定见根目录的[资料整理与练习检查规范](../../../../规范.md)，当前进度见[学习背景](../../../../学习背景.md)。

每套作答后按“请求检查 → 自行修改 → 再检查”循环，当前套必做内容无正确性问题后再进入下一套，可选优化不影响通过。本周官方 Psets 完成后，进入[额外持续练习](../practice/README.md)，沿用同一检查流程；已通过的作业不必重做。

## 来源与数据库管理

资料核对与下载日期：2026-10-21。下载地址均取自对应官方题目页，资源路径中的 `2024` 是官网提供的版本号，未改写为当前年份。下载地址、压缩包校验值、数据库校验值与各表行数见 [sources.json](sources.json)。

数据库和临时输出被本目录的 `.gitignore` 忽略；中文说明、表结构和作答文件可以纳入 Git。以后在其他电脑恢复时，在本目录运行：

```sh
for exercise in packages dese moneyball; do
  curl -fL "https://cdn.cs50.net/sql/2024/x/psets/1/${exercise}.zip" -o "${exercise}.zip" &&
  unzip -n "${exercise}.zip"
done
```

`unzip -n` 不覆盖已有文件，可保留已写的作答；缺失的数据库会被恢复。

题目来自 CS50 / Harvard University，中文内容根据原题与实际数据库整理，并非官方译文。课程资料及中文改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，见[课程许可](https://cs50.harvard.edu/sql/license/)。Moneyball 数据另有许可，见其题目说明。
