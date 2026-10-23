# Week 0 原创持续练习

本批 5 套、每套 8 题，共 40 题，均为 **AI 原创中文题目及固定数据**，不属于官方作业翻译。题量不设总上限，后续按实际困难追加；完成多少题不等于已掌握。

学习流程是“视频 → 自己简易笔记 → AI 润色 → 复习 → 本周官方 Psets → 额外 practice”。目前已在观看 Week 2，这是学习进度事实；本目录用于按需巩固 Week 0，不要求退回或暂停 Week 2。

每套 8 题可分成每天少量练习，也允许按题或按部分题号请求 AI 检查，无需等整套写完。按“检查 → 自己修改 → 再检查”循环，当前套 8 题均没有正确性问题后再进入下一套。可选的表达或性能优化不阻止通过。检查时看完整结果、列顺序与别名、NULL、日期端点、并列和排序，不能只看行列数；先在对话里报告问题与提示，作答由你修改，不写 review.md。未完成题目不提前给答案。

## 顺序与导航

1. [01 个人书架](01-book-shelf/README.md)：明细筛选、文本匹配、未知值、零行结果。
2. [02 社区放映安排](02-screenings/README.md)：连续日期与离散年份、AND/OR 组合、日期端点。
3. [03 学习时段记录](03-study-sessions/README.md)：逐行计算、实数除法、NULL 传播、稳定排序与分页。
4. [04 气象观测记录](04-weather-stations/README.md)：整体统计、COUNT 的对象、已知零值与缺测、无匹配聚合。
5. [05 小店商品目录](05-shop-catalog/README.md)：明细与整体汇总、不同值及组合、价位和商品排名。

建议依次练习；各套数据互不依赖，当前只准备材料，未记为已作答或掌握。统一导航与分套 README 均只给预期行列数和字段结构，不提供完整结果。

## 范围与文件

知识对齐 [CS50 SQL Week 0 官方笔记](https://cs50.harvard.edu/sql/notes/0/)；官方仅作范围依据，情境与数据独立设计。

只练单表 SELECT、WHERE、AND/OR/NOT、常量 IN、NULL、LIKE、BETWEEN、ORDER BY、LIMIT/OFFSET、别名、逐行表达式、COUNT/SUM/AVG/MIN/MAX、ROUND、DISTINCT。不使用 JOIN、GROUP BY、HAVING、子查询、集合操作、WITH 或窗口函数。建表与写入是给定的输入脚手架，不是设计题或待作答内容。

每套包含 `setup.sql`、`self-test.sql`、`README.md` 与仅含中文题意注释的 `1.sql`～`8.sql`。每题写一条只读查询，要求的行含义、字段顺序、别名、英文筛选原值、NULL、排序、范围均见对应文件。数据里的英文名字是虚构数据，不是人物资料。

## 本地运行

先进入某套目录，例如从仓库根目录执行：

```sh
cd sql-exercise/cs50-sql/week-0/practice/01-book-shelf
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
sqlite3 -bail -header -column practice.db < 1.sql
```

其余题将 `1.sql` 换成对应编号。各套使用本目录自己的独立 `practice.db`，不能共用数据库。不创建或分发 `.db` 文件；重新执行 setup 会删除并重建本套输入表及固定数据，**不会修改你的 SQL 作答文件**。只对本套练习库运行，不对官方 Psets 或其他库运行。

自测可独立执行，检查库完整性、字段结构与输入行数。预期三条检查的 `ok` 均为 1，具体 expected/actual 数量见各套 README；失败时 `-bail` 中止。它不是判题器，不读取答案，不提供题目结果，也不能检查所有输入值是否改变。若误改输入数据，请重建后再查询。

本目录 `.gitignore` 忽略 `*.db`、`*.db-journal`、`*.db-shm`、`*.db-wal`、`*.sqlite`、`*.sqlite3` 及相关数据库辅助文件。临时结果统一写入 `.tmp/`、`tmp/`、`output/`、`outputs/` 或使用 `.tmp`、`.out`、`.log` 后缀。`setup.sql`、`self-test.sql`、README 与用户作答均保留跟踪，不被忽略。
