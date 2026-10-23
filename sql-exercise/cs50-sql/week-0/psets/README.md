# CS50 SQL · Week 0 练习

[官方 Problem Set 0](https://cs50.harvard.edu/sql/psets/0/) · [本周笔记](../notes/note.md)

## 本周需要完成什么

按官方要求，完成 Cyberchase、Players，并在 36 Views 与 Normals 中任选一套。四套都已准备到本地，方便自行选择；不必为了完成本周要求做完全部四套。

| 练习 | 要求 | 内容 | 本地题目 |
|---|---|---|---|
| Cyberchase | 必做，13 题 | 动画剧集、日期、主题与计数 | [开始练习](cyberchase/README.md) |
| 36 Views | 与 Normals 二选一，10 题 | 版画信息、图像指标、排序与聚合 | [查看题目](views/README.md) |
| Normals | 与 36 Views 二选一，10 题 | 经纬度、不同深度的海洋温度常年值 | [查看题目](normals/README.md) |
| Players | 必做，10 题 | 棒球球员、出生地、日期和统计 | [查看题目](players/README.md) |

可以从 Cyberchase 的 `1.sql` 开始，逐题完成。每套目录均包含中文 `README.md`、官方数据库、从数据库导出的 `schema.sql` 和编号 SQL 作答文件；下载时编号文件为空，练习时在其中填写查询。

## 题目文档的阅读方式

每套 README 沿用官方题目的主要顺序：背景、练习文件、数据库结构、逐题要求、使用方式、自测和致谢。每题的任务、输出、排序等要求分开写明，结果行列数集中在自测部分，便于边读边练习。

题目中的英文姓名、地址、作品标题、关键词、类型值、列名和指定别名保留原文，中文帮助理解；用于 SQL 比较的字符串应使用实际英文值。调查题仅保留客户提供的英文线索，不把尚待查明的完整物品名或目的地补成答案。官方要求、本地澄清和 AI 拟题分别标明，已确认的题目变体继续保留。这一整理方式适用于已准备与以后各周的练习。

## 使用 sqlite3 自测

系统已有 `sqlite3`，不用安装 Python 包。从项目根目录的终端运行：

```sh
cd sql-exercise/cs50-sql/week-0/psets/cyberchase
sqlite3 -readonly cyberchase.db
```

进入后，下面这些命令在 SQLite 提示符中运行：

```text
.headers on
.mode column
.tables
.schema episodes
.read 1.sql
```

- `.headers on` 显示列标题，`.mode column` 按列显示结果。
- `.tables` 查看表名，`.schema episodes` 查看表结构。
- 在编辑器中保存 `1.sql` 后，使用 `.read 1.sql` 执行。修改后再次保存、再次执行即可。
- 用 `.quit` 退出。以点开头的命令不加分号；SQL 查询需要分号。
- `-readonly` 以只读方式打开数据库，适合本周查询练习。

也可以不进入交互界面，在同一目录的终端中直接执行：

```sh
sqlite3 -readonly -header -column cyberchase.db < 1.sql
```

需要检查返回行数时，先以默认格式导出到临时结果文件再计数：

```sh
sqlite3 -readonly cyberchase.db < 1.sql > output.txt
wc -l output.txt
```

在本周数据的文本值不含换行、每行结果对应一行文本时，这样可以辅助核对行数。不要给这个计数命令加 `-header`，否则表头也会被计入。空白 SQL 文件执行时没有结果，属于尚未作答。

其他练习使用相同方式，把目录、数据库名和表名换成对应练习即可。操作命令中的路径均以当前工作目录为基准，先确认自己位于对应练习目录。

## 写题与完成后检查

- 每个编号文件保存一条回答该题的查询；自由探索题可以用注释写清自己的问题。
- 保留原题要求的列顺序、英文别名、范围边界和排序方向。
- 先自行用 `sqlite3` 检查语法、结果内容与官方给出的结果行列数。行列数一致不代表所有条件都正确。
- 全部或部分完成后，告诉 AI 练习名称和题号，例如“检查 cyberchase 的 1～6 题”。AI 再读取你的文件、运行查询，并检查题意、结果、排序、空值和边界条件。
- 原题要求自选问题或位置时，AI 在准备或更新整批资料时逐套检查，提前提供具体题目，保留官方要求，标明 AI 拟题，并由你完成查询。后续每周沿用同一流程，详见根目录[学习资料整理规范](../../../../规范.md#psets-准备与开放题处理)。

本周四套练习的开放环节均已有具体题目：

| 练习 | 开放题 | 本地处理 |
|---|---|---|
| Cyberchase | [第 13 题](cyberchase/README.md#第-13-题ai-拟题) | 已有 AI 拟题；保留学习者已完成并确认的年份变体 |
| Normals | [第 3 题](normals/README.md#第-3-题ai-拟题代选位置) | 已提供 AI 代选坐标；保留学习者已完成的多位置扩展 |
| Players | [第 10 题](players/README.md#第-10-题ai-拟题) | 筛选指定首次出场期间内、身高至少 75 英寸的球员，列出最高的 10 人 |
| 36 Views | [第 10 题](views/README.md#第-10-题ai-拟题) | 筛选亮度至少 0.5 的北斋作品，列出熵最高的 5 幅 |

当前进度见根目录的[学习背景](../../../../学习背景.md)。检查结果直接在对话中反馈，不再生成独立检查记录文档。

每套作答后按“请求检查 → 自行修改 → 再检查”循环，当前套必做内容无正确性问题后再进入下一套，可选优化不影响通过。本周官方 Psets 完成后，进入[额外持续练习](../practice/README.md)，沿用同一检查流程；已通过的作业不必重做。

## 下载来源与数据库管理

数据库和空白 SQL 文件均来自官方题目链接提供的压缩包，下载日期为 2026-10-20。各题中文说明基于当日页面译写；官方下载资源与题目路径仍使用 `2024`，按官网提供的地址保留，未擅自改成年份 2026。

原始地址、文件大小、校验值与数据库结构信息记录在 [sources.json](sources.json)。四个数据库都在本地；数据库文件被本目录的 `.gitignore` 忽略，避免把大体积课程数据加入 Git。SQL 作答文件、中文题目和结构说明可以正常纳入版本管理。

如果以后在另一台电脑上恢复数据，在 `psets/` 中运行以下命令；需要系统提供 `curl` 和 `unzip`。已存在文件时，`unzip -n` 不覆盖已有 SQL 答案：

```sh
for exercise in cyberchase views normals players; do
  curl -fL "https://cdn.cs50.net/sql/2024/x/psets/0/${exercise}.zip" -o "${exercise}.zip" &&
  unzip -n "${exercise}.zip"
done
```

## 资料署名

课程题目作者为 CS50 / Harvard University。中文题目经过翻译和本地学习流程整理，并非官方译文。课程资料采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)；中文改编采用相同许可。来源见[课程许可页](https://cs50.harvard.edu/sql/license/)和各练习顶部的官方链接。球员数据的独立来源与许可见对应练习说明。
