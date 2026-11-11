# CS50 SQL · Week 0

最近更新：2026-11-11

本周主题是 Querying：在单表数据上选列、筛选、排序、逐行计算和整批聚合，对应 **S1 · SQL 基础 · 卷1**。

| 入口 | 内容 |
|---|---|
| [官方视频](https://cs50.harvard.edu/sql/weeks/0/) | 课程视频与资源下载入口 |
| [官方笔记](https://cs50.harvard.edu/sql/notes/0/) | 官方笔记原文，供核对 |
| [本地笔记](notes/note.md) | 单表查询主线、方法选择速查与来源；由 AI 撰写，学习者复查并亲手运行示例 |
| [课堂源码](lecture-source/README.md) | 官方源码、`longlist.db`、中文注释与校验清单 |
| [官方 Psets 中文说明](psets/README.md) | Cyberchase、Players 必做，36 Views 与 Normals 二选一 |
| [额外持续练习](practice/README.md) | 3 套、19 题，含固定数据、逐行计算和不分组聚合 |

## 本周流程（S1 重建版）

按“看视频 → 复查讲义并亲手运行示例 → 复习 → 官方 Psets → 额外持续练习”推进。两类练习都逐套按“作答 → 检查 → 自行修改 → 再检查”循环，当前套必做内容通过后，再开始下一套；每天可以只做一部分。

练习验收按[学习路线](../../../学习路线.md)§2 的三层标准执行；只答对答案或依赖提示完成不计入通过。

继续学习时以[学习背景](../../../学习背景.md)为准；已有作答和检查结论继续有效。

## 档位总表

档位定义见[学习路线](../../../学习路线.md)§2。Week 0 的方法选择（L3）指具有语义差异的选择：`BETWEEN` 排除端点、`NOT` 范围、`IS NULL` 与值条件混合、`DISTINCT` 与 `COUNT(DISTINCT)`、空输入下聚合的 0 与 NULL；`BETWEEN` 与等价比较写法互换不算 L3。

| 练习 | 题数 | 档位 |
|---|---|---|
| Psets · Cyberchase | 13 | Q1～Q3、Q10、Q11 L1；Q4～Q9 L2；Q12、Q13 L3 |
| Psets · Players | 10 | Q1、Q2、Q5 L1；Q3、Q4、Q6、Q9 L2；Q7、Q8、Q10 L3 |
| Psets · 36 Views | 10 | Q1 L1；Q2～Q6、Q8 L2；Q7、Q9、Q10 L3 |
| Psets · Normals | 10 | Q1 L1；Q2～Q5、Q7～Q9 L2；Q3 自选位、Q6、Q10 L3 |
| Practice · 01 个人书架 | 6 | Q1 L1；Q2、Q3 L2；Q4、Q5 L3；Q6 L4 |
| Practice · 02 社区放映 | 7 | Q1、Q2 L2；Q3～Q6 L3；Q7 L4 |
| Practice · 03 气象观测 | 6 | Q1、Q2 L2；Q3～Q5 L3；Q6 L4 |

三套 Practice 整体从 L1 递进到 L4：01 覆盖 L1→L4 全阶梯，02 聚焦条件与去重语义（L2→L3），03 聚焦聚合语义与空输入（L2→L4）。官方 Psets 题目顺序是官方安排，档位标注只说明每题认知负担，不改变官方顺序。

课堂脚本、官方作业和原创练习各用自己的数据库，不混用。资料准备不代表已经看完视频、复习或完成练习。
