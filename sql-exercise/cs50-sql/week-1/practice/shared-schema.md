# Week 1 Practice 共用表结构

四套练习使用同一套学生选课数据，让注意力放在查询方法上。每套可用自己的 `setup.sql` 重建数据，也可以直接打开 Practice 根目录的 `practice.db`。

## 表与一行含义

### `students`

一行是一名学生。`id` 区分学生；`name` 可以相同，不能只按姓名区分人。

| 字段 | 含义 |
|---|---|
| `id` | 学生编号，主键 |
| `name` | 姓名 |

### `courses`

一行是一门课程。`id` 是课程编号，`name` 是课程名。

| 字段 | 含义 |
|---|---|
| `id` | 课程编号，主键 |
| `name` | 课程名 |

### `enrollments`

一行是一名学生在一门课程、一个学期里的一条选课记录。组合主键是 `(student_id, course_id, term)`。

| 字段 | 含义 |
|---|---|
| `student_id` | 学生编号，关联 `students.id` |
| `course_id` | 课程编号，关联 `courses.id` |
| `term` | `2024-Fall` 或 `2025-Spring` |
| `status` | `completed` 完成，`withdrawn` 退课 |
| `grade` | 成绩，可以是 NULL；成绩为空但状态为 `completed` 时仍算完成 |

## 用于观察的边界

- 学生 1 和 3 都叫 Alex Kim，但编号不同。
- 学生 7 Gale Xu 没有选课记录。
- 课程 4 Open Seminar 没有选课记录。
- 学生 2 有成绩为 NULL 的完成记录；学生 4、5 有退课记录。
- 同一学生可在不同学期有记录，统计“记录数”和“不同课程数”时要先分清单位。
