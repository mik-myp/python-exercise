# Week 1 Practice 共用表结构

最近更新：2026-12-02

[Week 1 Practice 入口](README.md) · [数据库准备](README.md#数据库准备)

前置专项与四套本地巩固练习共用这套学生选课数据，便于把注意力集中在查询方法本身。

## 表结构

### `students`

一行是一名学生。`id` 唯一区分学生；姓名可能重复，不能只按 `name` 区分人。

| 字段 | 含义 |
|---|---|
| `id` | 学生编号，主键 |
| `name` | 姓名 |

### `courses`

一行是一门课程。

| 字段 | 含义 |
|---|---|
| `id` | 课程编号，主键 |
| `name` | 课程名 |

### `enrollments`

一行是一名学生在一门课程、一个学期里的一条选课记录；组合主键为 `(student_id, course_id, term)`。

| 字段 | 含义 |
|---|---|
| `student_id` | 学生编号，关联 `students.id` |
| `course_id` | 课程编号，关联 `courses.id` |
| `term` | 学期：`2024-Fall` 或 `2025-Spring` |
| `status` | 状态：`completed`（完成）或 `withdrawn`（退课） |
| `grade` | 成绩，可为 `NULL`；成绩为空但状态为 `completed` 仍算完成 |

## 关键数据边界

- 学生 `1` 和 `3` 同名（均叫 `Alex Kim`），但编号不同。
- 学生 `7`（`Gale Xu`）没有任何选课记录。
- 课程 `4`（`Open Seminar`）没有任何选课记录。
- 学生 `2` 有成绩为 `NULL` 的完成记录；学生 `4`、`5` 有退课记录。
- 同一学生可在不同学期选同一门课，统计“记录数”和“不同课程数”前需先确认粒度。
