# CS50 SQL · Week 2

最近更新：2026-11-11

本周主题是 Designing：设计表、类型、关系与约束，并修改表结构，对应 **S1 · SQL 基础 · 卷3**。

| 入口 | 内容 |
|---|---|
| [官方视频](https://cs50.harvard.edu/sql/weeks/2/) | 课程视频与资源下载入口 |
| [官方笔记](https://cs50.harvard.edu/sql/notes/2/) | 官方笔记原文，供核对 |
| [本地笔记](notes/note.md) | 规范化、类型、键与约束、刷卡模型和结构修改；由 AI 撰写，学习者复查并亲手运行示例 |
| [课堂源码](lecture-source/README.md) | 12 个官方 SQL 文件，注释已译为中文 |
| [官方 Psets 中文说明](psets/README.md) | ATL、Happy to Connect、Union Square Donuts 三套设计作业 |
| [额外持续练习](practice/README.md) | 3 套、20 题，含固定测试数据、事件表设计与独立约束探针 |

## 本周流程（S1 重建版）

按“看视频 → 复查讲义并亲手运行示例 → 复习 → 官方 Psets → 额外持续练习”推进。两类练习逐套按“作答 → 检查 → 自行修改 → 再检查”循环，每天可以只做一个单元。练习验收按[学习路线](../../../学习路线.md)§2 的三层标准执行。

当前编号 SQL、`design.md` 和 `answers.md` 为新版空白作答，从本周业务要求重新实现。

## 档位总表

档位定义见[学习路线](../../../学习路线.md)§2。本周 L1 是按给定对象和约束完成同类结构，L2 每题新增一个设计或迁移判断，L3 从业务事实自行决定对象身份、关系或结构修改方式，L4 组合多个约束、历史数据和验证场景。

| 练习 | 验收点 | 档位 |
|---|---|---|
| Psets · ATL | A1～A10 | A1～A4 L1；A5～A7 L2；A8 L3；A9～A10 L2 |
| Psets · Happy to Connect | C1～C12 | C1～C5 L1；C6～C7 L2；C8～C10 L3；C11～C12 L2 |
| Psets · Union Square Donuts | D1～D12 | D1～D6 L1；D7～D8 L2；D9～D10 L3；D11～D12 L2 |
| Practice · 01 社区会员卡 | 5 题 | Q1 L1；Q2 L2；Q3 L3；Q4 L3；Q5 L3 |
| Practice · 02 校园选课 | 8 题 | Q1～Q4 L2；Q5 L3；Q6 L3；Q7 L4；Q8 L3 |
| Practice · 03 会员签到表升级 | 7 题 | Q1 L1；Q2 L2；Q3 L2；Q4 L3；Q5 L3；Q6 L3；Q7 L4 |

官方 Psets 的验收点是用于检查设计的 AI 情境，不是新增官方题目；表结构、命名和合理等价实现仍由学习者决定。

课堂脚本、官方作业和原创练习各用自己的数据库，不混用。资料准备不代表已看完视频、复习或完成练习。
