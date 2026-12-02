# CS50 SQL · Week 1 练习

最近更新：2026-12-02

[本周中文笔记](../notes/note.md) · [官方 Problem Set 1](https://cs50.harvard.edu/sql/psets/1/) · [Week 1 视频](https://cs50.harvard.edu/sql/weeks/1/) · [Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/)

本目录收录 CS50 SQL 官方 Problem Set 1 的中文整理与随题资料，聚焦 **Relating**（关联查询、子查询、集合运算与分组聚合）。如需按知识点额外巩固，见[本地自建巩固练习](../practice/README.md)。

## 本周练习

官方要求完成以下全部三套练习，没有二选一。

| 练习 | 内容 | 作答文件 | 中文题目 |
|---|---|---|---|
| Packages, Please | 根据客户线索和扫描记录调查 3 件失踪邮件或包裹 | `packages/log.sql`、`packages/answers.txt` | [开始调查](packages/README.md) |
| DESE | 马萨诸塞州的学校、学区、支出、毕业率与教师评价，共 13 题 | `dese/1.sql`～`13.sql` | [查看题目](dese/README.md) |
| Moneyball | 棒球球员、球队、薪资与比赛表现，共 12 题 | `moneyball/1.sql`～`12.sql` | [查看题目](moneyball/README.md) |

各套目录均已备好官方数据库、作答模板、中文 `README.md` 以及导出的 `schema.sql`（仅供查阅表结构，无需执行建表）。

## 作答约定

- **DESE 与 Moneyball**：每个编号 SQL 文件只写一条完整查询，只输出题目要求的列。通过题目给出的姓名、年份等线索确定目标，不要把查到的 `id` 写死。
- **Packages**：在 `log.sql` 中按案件分段记录多步查询及 `--` 调查注释，在 `answers.txt` 原有英文问题后填写结论，不套用“一题一条 SQL”。
- **保留英文原值**：题目中的英文姓名、地址、类型值、列名和输出别名均保留原文；SQL 字符串比较以数据库实际值为准。
- **自选与固定题**：DESE 第 13 题为官方开放题，本地已提供[具体 AI 拟题](dese/README.md#第-13-题ai-拟题)；Packages 三个案件与 Moneyball 12 题均为固定题。

## 使用 sqlite3 自测

也可使用可视化 SQLite 客户端。若使用命令行，从项目根目录进入对应练习目录：

```sh
cd sql-exercise/cs50-sql/week-1/psets/dese
sqlite3 -readonly dese.db
```

进入 SQLite 交互模式后常用命令：

```text
.headers on
.mode column
.tables
.schema schools
.read 1.sql
.quit
```

保存 SQL 后运行 `.read` 即可执行；Packages 改为 `.read log.sql`，会依次运行日志中的查询。三个数据库相互独立，切换练习时需打开对应的 `.db` 文件。

也可以在对应练习目录下直接从终端运行：

```sh
sqlite3 -readonly -header -column dese.db < 1.sql
```

结果较多时可重定向到临时文件并统计行数：

```sh
sqlite3 -readonly dese.db < 1.sql > output.txt
wc -l output.txt
```

> **注意**：上述计数不含表头，仅适用于每条结果占一行文本的查询；行列数一致仅作辅助自测，仍需核对内容、空值与排序。

## 数据恢复与许可

数据库与临时输出已被本目录 `.gitignore` 忽略。在新环境恢复官方数据库时，在本目录运行：

```sh
for exercise in packages dese moneyball; do
  curl -fL "https://cdn.cs50.net/sql/2024/x/psets/1/${exercise}.zip" -o "${exercise}.zip" &&
  unzip -n "${exercise}.zip"
done
```

`unzip -n` 不会覆盖已有作答文件，只会补全缺失文件。若需重新核对或替换已有 `.db`，先备份本地文件，再按 [sources.json](sources.json) 中的原始地址与校验值重新下载。

题目来自 CS50 / Harvard University，中文说明根据官方原题与随题数据库整理。课程资料及本中文改编采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，详见[课程许可](https://cs50.harvard.edu/sql/license/)；Moneyball 数据另有独立许可，见其题目说明。
