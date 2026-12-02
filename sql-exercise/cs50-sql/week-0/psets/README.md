# CS50 SQL · Week 0 官方作业

最近更新：2026-12-02

[官方 Problem Set 0](https://cs50.harvard.edu/sql/psets/0/) · [本周笔记](../notes/note.md) · [本地巩固练习](../practice/README.md)

本目录收录 Week 0 官方四套作业的中文译写题面、数据库结构与本地作答文件。

## 本周作业概览

按官方要求，必做 **Cyberchase** 和 **Players**，并在 **36 Views** 与 **Normals** 中二选一。四套资料均已备妥，可按需选择或全部练习。

| 练习 | 官方要求 | 主题内容 | 题目入口 |
|---|---|---|---|
| Cyberchase | 必做（13 题） | 动画剧集、播出日期、知识主题与计数 | [开始练习](cyberchase/README.md) |
| 36 Views | 与 Normals 二选一（10 题） | 浮世绘版画信息、图像指标、排序与聚合 | [查看题目](views/README.md) |
| Normals | 与 36 Views 二选一（10 题） | 经纬度网格、不同深度的海洋温度常年值 | [查看题目](normals/README.md) |
| Players | 必做（10 题） | MLB 棒球球员、出生地、出场日期与统计 | [查看题目](players/README.md) |

每套目录包含中文 `README.md`、官方 `.db` 数据库（未入库，缺失时见下方恢复步骤）、导出的 `schema.sql` 以及 `1.sql`～`N.sql` 作答文件。

## 阅读与作答约定

- **英文原值**：SQL 比较用的姓名、作品名、关键词、类型编码、列名和指定别名均保留英文原文，中文仅作释义。
- **单题单查询**：每个编号 `.sql` 文件写一条完整 SQL 查询并以分号结尾，不依赖记录的固定 `"id"`。
- **严守规范**：保持题目要求的列顺序、英文别名、日期/数值边界和排序方向；行列数一致仅作辅助自检。
- **检查反馈**：完成部分或全部题目后，告知 AI 练习名与题号（如“检查 cyberchase 1～6 题”），由 AI 核对结果、边界与排序。

四套练习末尾均包含官方开放题，本地已为其约定具体题目（原题开放要求继续保留）：

| 练习 | 开放题 | 本地约定 |
|---|---|---|
| Cyberchase | [第 13 题](cyberchase/README.md#第-13-题ai-拟题) | 查询仅在 2018 或 2023 年播出且已记录主题的剧集（已确认变体） |
| Normals | [第 3 题](normals/README.md#第-3-题ai-拟题代选位置) | 已保留三位置扩展作答，另附 AI 单位置备选坐标 |
| Players | [第 10 题](players/README.md#第-10-题ai-拟题) | 筛选 2000～2009 年首次出场、身高至少 75 英寸的最高 10 名球员 |
| 36 Views | [第 10 题](views/README.md#第-10-题ai-拟题) | 筛选亮度至少 0.5 的北斋作品中熵最高的 5 幅 |

## 使用 sqlite3 本地运行

除了可视化 SQLite 客户端，也可以用命令行只读运行查询。以下以 `cyberchase` 为例，其他套题替换目录、库名与表名即可。

### 交互模式

```sh
cd sql-exercise/cs50-sql/week-0/psets/cyberchase
sqlite3 -readonly cyberchase.db
```

进入 `sqlite>` 提示符后常用命令（点命令不加分号，SQL 语句加分号）：

```text
.headers on
.mode column
.tables
.schema episodes
.read 1.sql
.quit
```

### 命令行直接执行与行数统计

不进入交互界面，直接按列格式输出结果：

```sh
sqlite3 -readonly -header -column cyberchase.db < 1.sql
```

导出结果并统计数据行数（适用于字段不含换行的结果）：

```sh
sqlite3 -readonly cyberchase.db < 1.sql > output.txt
wc -l output.txt
```

> **注意**：统计行数时不要加 `-header`，否则表头也会被计入行数。

## 下载与数据库恢复

官方数据库与初始模板来自官方随题压缩包（本地核对日期：2026-10-20；官网下载路径保留 `2024`）。原始链接与校验信息见 [sources.json](sources.json)。

四个 `.db` 文件不随 Git 仓库分发。新环境恢复数据时，进入 `psets/` 目录运行以下命令（需要 `curl` 和 `unzip`）：

```sh
for exercise in cyberchase views normals players; do
  curl -fL "https://cdn.cs50.net/sql/2024/x/psets/0/${exercise}.zip" -o "${exercise}.zip" &&
  unzip -n "${exercise}.zip"
done
```

> **提示**：`unzip -n` 不会覆盖已有的 `.sql` 作答，也不会替换本地已存在的 `.db`。若需重新核对或替换单个数据库，请先备份原库再按 `sources.json` 单独下载。另外，`cyberchase.db` 曾因页布局差异导致文件级 SHA-256 不同，但其 140 行逻辑数据与官方完全一致。

## 来源与许可

- 原题与随题资料版权归 CS50 / Harvard University 所有，遵循 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可（见[课程许可页](https://cs50.harvard.edu/sql/license/)）。
- 本目录中文题面为非官方译写与整理，采用相同许可；Players 等第三方数据集的独立许可见对应题面说明。
