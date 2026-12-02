# 01 · 子查询与连接基础

[Week 1 Practice 入口](../README.md) · [共用表结构](../shared-schema.md) · [示例 examples.md](examples.md) · [分层提示 hints.md](hints.md)

本套为本地自建巩固练习（非官方题目）。先阅读 [examples.md](examples.md) 中对应示例，再完成下方独立练习；卡住时按题号查阅 [hints.md](hints.md)。

## 题目

### 1. 秋季两门课的完成学生

找出在 `2024-Fall` 完成 `SQL Basics` 或 `Python Lab` 的学生。写出学生编号，每名学生的编号只出现一次。

### 2. 秋季 Python 成绩高于 SQL 成绩的学生

比较同一学生在 `2024-Fall` 的 `Python Lab` 与 `SQL Basics` 成绩，找出 `Python Lab` 成绩更高的学生。写出学生编号、`Python Lab` 成绩和 `SQL Basics` 成绩，一名学生一行；只比较两门课均为 `completed` 且成绩已填写的记录。

### 3. 春季完成记录与学生姓名

列出 `2025-Spring` 的每一条完成记录。写出学生编号、学生姓名和课程编号；一行对应一条完成记录。

### 4. 秋季全部选课记录

列出 `2024-Fall` 的全部选课记录，包括完成和退课。写出学生编号、学生姓名和课程名；一行对应一条选课记录。

### 5. 完成过 Python Lab 的学生名单

不限学期，找出完成过 `Python Lab` 的学生。写出学生编号和姓名；每名学生只出现一次，同名学生不能合并。

### 6. 春季课程与学生名单

列出 `2025-Spring` 的课程与学生选课名单。写出课程编号、课程名和学生编号；一行对应一条选课记录。
