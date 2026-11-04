# Week 3 官方 Psets

本页按 [官方 Problem Set 3](https://cs50.harvard.edu/sql/psets/3/) 实际列出的全部练习准备，两套均在本周范围内，没有二选一分支。

1. [Don’t Panic!](dont-panic/README.md)：在虚构数据库中更新账户并处理触发器记录。
2. [Meteorite Cleaning](meteorites/README.md)：导入并清洗陨石 CSV，建立规定的最终表。

逐套作答，检查意见直接在对话反馈，不自动修改学习者 SQL。可使用本地 `sqlite3` 或可视化客户端，具体重置、自测与文件要求见各套说明。官方 distribution 与下载来源、SHA-256 一并保存；不提前提供挑战答案。

## 档位与验收（M1 重建）

档位定义见[学习路线](../../../../学习路线.md)§2，验收按该节三层标准执行。官方题目没有增加自选任务。

| 练习 | 档位 | 说明 |
|---|---|---|
| Don’t Panic! | L3～L4 | 修改密码、处理触发器日志、制造误导记录，需要安排操作顺序并核对全部相关列 |
| Meteorite Cleaning | L2～L3 | 导入中转数据，依次处理空值、精度、筛选、排序与新编号，能从零重建目标库 |

`hack.sql` 与 `import.sql` 已恢复为新版空白作答；旧文件保留在 [`../../archive-2026-10/week-3/psets/`](../../archive-2026-10/week-3/psets/)，不作为通过依据。
