# Week 0 本地巩固练习

最近更新：2026-12-02

[Week 0 官方作业](../psets/README.md) · [本周笔记](../notes/note.md)

本目录包含 3 套共 19 道**本地自建巩固练习**（非 CS50 官方题目），用于强化 Week 0 单表查询与基础统计能力，建议按 01～03 顺序完成。

## 练习范围

覆盖 `SELECT`、`WHERE`、`AND`、`OR`、`NOT`、`NULL`、`LIKE`、`BETWEEN`、`ORDER BY`、`LIMIT`、别名、逐行计算、不分组聚合函数与 `DISTINCT`。按组统计（`GROUP BY`）留待 Week 1。

## 练习目录

| 序号 | 练习套题 | 题数 | 训练重点 |
|---|---|---|---|
| 01 | [个人书架](01-book-shelf/README.md) | 6 题 | 基础查询、`NULL` 判断、逐行计算与整批统计 |
| 02 | [社区放映安排](02-screenings/README.md) | 7 题 | 组合条件、区间筛选、去重计数与整批统计 |
| 03 | [气象观测记录](03-weather-stations/README.md) | 6 题 | 明细筛选、单位换算、非空计数、温差与空输入边界 |

## 使用方式

在 SQLite 客户端（或命令行 `sqlite3`）中为当前套题新建数据库，导入该套目录下的 `setup.sql` 建表并灌入测试数据，随后按各套 README 依次完成 `1.sql`～`N.sql`。完成后可交由 AI 检查。
