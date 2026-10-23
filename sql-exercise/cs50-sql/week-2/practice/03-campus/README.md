# 校园选课

一名学生可以选多门课，一门课也可以有多名学生。同一组合在不同学期可以再出现。先在 `design.md` 说明关系，再在 `schema.sql` 建表，然后导入 `seed.sql`。查询写在 `1.sql`～`3.sql`。新连接要开启外键。

表：`students`。一行是一名学生。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `student_no` | 学号，必须填写且唯一 |
| `name` | 姓名，必须填写，允许同名 |
| `email` | 可以是 NULL；填了的话必须唯一 |

表：`courses`。一行是一门课，不是某学期的一次开课。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `code` | 课程代码，必须填写且唯一 |
| `title` | 课程名，必须填写，允许同名 |
| `credits` | 学分，必须是 1 到 6 的整数 |

表：`enrollments`。一行是某学生在某学期选某门课。不要把姓名或课程名复制进来。

| 字段 | 含义 |
|---|---|
| `student_id` | 学生编号，必须填写，引用 `students.id` |
| `course_id` | 课程编号，必须填写，引用 `courses.id` |
| `term` | 学期，只允许 `2026-spring` 或 `2026-fall` |
| `status` | `enrolled` 在修，`completed` 已修完；省略时为 `enrolled` |

`student_id`、`course_id`、`term` 共同作为主键。只改状态不能在同学期再写一条。

## 题目

### 1. 解释关系

在 `design.md` 说明三张表各自一行代表什么，以及为什么学生和课程是多对多。为什么姓名不能唯一？为什么学期不能只是备注？

### 2. 自行建表

在 `schema.sql` 按上表创建三张表。注意组合主键的每一列都不能为空。

### 3. 导入数据

导入 `seed.sql`。确认同名学生仍是不同编号，也有没选课的学生和没人选的课。

### 4. 验证约束

逐个运行探针。每个文件都会回滚。

| 文件 | 结果 | 原因 |
|---|---|---|
| `probes/01-duplicate-student-id.sql` | 拒绝 | 学生编号不能重复 |
| `probes/02-duplicate-student-no.sql` | 拒绝 | 学号不能重复 |
| `probes/03-null-student-no.sql` | 拒绝 | 学号不能为空 |
| `probes/04-null-student-name.sql` | 拒绝 | 学生姓名不能为空 |
| `probes/05-same-student-name.sql` | 成功 | 不同编号允许同名 |
| `probes/06-duplicate-email.sql` | 拒绝 | 非空邮箱不能重复 |
| `probes/07-another-null-email.sql` | 成功 | 已有空邮箱时仍允许省略邮箱 |
| `probes/08-duplicate-course-id.sql` | 拒绝 | 课程编号不能重复 |
| `probes/09-duplicate-course-code.sql` | 拒绝 | 课程代码不能重复 |
| `probes/10-null-course-code.sql` | 拒绝 | 课程代码不能为空 |
| `probes/11-null-course-title.sql` | 拒绝 | 课程名称不能为空 |
| `probes/12-same-course-title.sql` | 成功 | 不同课程允许同名 |
| `probes/13-null-credits.sql` | 拒绝 | 学分不能为空 |
| `probes/14-credits-below-minimum.sql` | 拒绝 | 零学分不在允许范围内 |
| `probes/15-credits-above-maximum.sql` | 拒绝 | 七学分不在允许范围内 |
| `probes/16-fractional-credits.sql` | 拒绝 | 小数学分不在允许的整数集合中 |
| `probes/17-minimum-credits.sql` | 成功 | 允许一学分的下边界 |
| `probes/18-maximum-credits.sql` | 成功 | 允许六学分的上边界 |
| `probes/19-duplicate-enrollment.sql` | 拒绝 | 同学期同学生同课程不能重复，即使状态不同 |
| `probes/20-another-term.sql` | 成功 | 相同学生与课程可以在另一个学期再次出现 |
| `probes/21-missing-student.sql` | 拒绝 | 选课不能引用不存在的学生 |
| `probes/22-missing-course.sql` | 拒绝 | 选课不能引用不存在的课程 |
| `probes/23-null-enrollment-student.sql` | 拒绝 | 组合主键中的学生编号不能为空 |
| `probes/24-null-enrollment-course.sql` | 拒绝 | 组合主键中的课程编号不能为空 |
| `probes/25-null-enrollment-term.sql` | 拒绝 | 组合主键中的学期不能为空 |
| `probes/26-unknown-term.sql` | 拒绝 | 只允许规定的两个学期 |
| `probes/27-unknown-status.sql` | 拒绝 | 选课状态只允许两个规定值 |
| `probes/28-null-status.sql` | 拒绝 | 显式空状态不会采用默认值 |
| `probes/29-default-status.sql` | 成功 | 省略状态应使用在修默认值 |

### 5. 秋季在修明细

写在 `1.sql`。

列出 2026-fall 且状态为 `enrolled` 的选课。每行是一条选课，不是一名学生的汇总。写出学生编号、学生姓名、课程代码、课程名和学期。

### 6. 每门课的秋季在修人数

写在 `2.sql`。

统计每门课在 2026-fall 有多少人在修。没有人在修的课也要留下，人数为 0。写出课程编号、代码、课程名和人数，人数多的在前。

### 7. 两个学期都选过同一门课

写在 `3.sql`。

找出在 2026-spring 和 2026-fall 都选过课程代码 `CS101` 的学生，不限状态。每人只出现一次。写出学生编号、姓名和邮箱。

### 8. 解释边界

在 `answers.md` 说明：同学期重复为什么失败，换学期为什么成功？允许为空的唯一邮箱为什么可以有多个空值，选课身份却不行？第 5 题和第 6 题的一行有什么不同？
