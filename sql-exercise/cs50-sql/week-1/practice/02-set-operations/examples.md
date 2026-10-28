# 示例题

示例展示完整推理和 SQL，不对应任何编号独立练习的答案。四个示例都使用相同的两个秋季名单：完成 `SQL Basics` 的学生，以及完成 `Data Ethics` 的学生。

## 示例 1：合并名单，每人只留一次

对应独立练习：第 1、2 题。

### 查询目标

合并 `2024-Fall` 完成 `SQL Basics` 和 `Data Ethics` 的学生，写出编号和姓名，每人只出现一次。

### 结果中的一行

一行是一名学生。两个查询必须都输出学生编号和姓名，才能按相同身份合并；不能只输出姓名，否则两位 Alex Kim 会被误当成同一人。

### 方法选择

这是“两个名单合在一起并去重”，使用 `UNION`。它比较整个输出行；编号不同，即使姓名相同也保留为不同学生。

### 从哪里出发与条件位置

两侧都从选课记录配上学生姓名。课程、学期和完成状态分别放在各自查询中，保证比较的是同学期的两个完成名单。

### 示例 SQL

```sql
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 1
UNION
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 3;
```

### 运行结果

| 学生编号 | 姓名 |
|---|---|
| 1 | Alex Kim |
| 2 | Beth Fox |
| 4 | Dana Yu |
| 6 | Fran Wu |

## 示例 2：合并记录，不去重

对应独立练习：第 3、4 题。

### 查询目标

保留 `2024-Fall` 完成 `SQL Basics` 和 `Data Ethics` 的全部完成记录，完成两门课的人出现两次。

### 结果中的一行

一行是一门课的完成记录，而不是一名学生。Beth Fox 有两条匹配记录，所以应该出现两行。

### 方法选择

这是“两个结果全部保留”，使用 `UNION ALL`。它不像 `UNION` 那样去除重复行。

### 从哪里出发与条件位置

仍分别形成两个列一致的名单，再把所有行接在一起。不要增加姓名以外的不同输出列，否则两侧无法对应。

### 示例 SQL

```sql
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 1
UNION ALL
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 3;
```

### 运行结果

| 学生编号 | 姓名 |
|---|---|
| 1 | Alex Kim |
| 2 | Beth Fox |
| 4 | Dana Yu |
| 6 | Fran Wu |
| 2 | Beth Fox |

## 示例 3：只保留两个名单共有的人

对应独立练习：第 5、6 题。

### 查询目标

找出 `2024-Fall` 同时完成 `SQL Basics` 和 `Data Ethics` 的学生。

### 结果中的一行

一行是一名同时出现在两个完成名单中的学生。

### 方法选择

这是“两个名单的共有部分”，使用 `INTERSECT`。不能用合并代替，因为合并会包含只完成其中一门的人。

### 从哪里出发与条件位置

两侧分别限定同一学期、完成状态和各自课程。Beth Fox 同时出现在两个名单中，因此成为共有结果。

### 示例 SQL

```sql
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 1
INTERSECT
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 3;
```

### 运行结果

| 学生编号 | 姓名 |
|---|---|
| 2 | Beth Fox |

## 示例 4：保留左侧有、右侧没有的人

对应独立练习：第 7、8 题。

### 查询目标

找出 `2024-Fall` 完成了 `SQL Basics`，但同学期没有完成 `Data Ethics` 的学生。

### 结果中的一行

一行是一名在第一个名单中、但不在第二个名单中的学生。

### 方法选择

这是“第一个名单减去第二个名单”，使用 `EXCEPT`。左右顺序不能交换：交换后会变成另一门课的差集。

### 从哪里出发与条件位置

左侧放必须完成的课程，右侧放需要排除的已完成课程。右侧也应限定完成状态；退课记录不是“已经完成另一门”。

### 示例 SQL

```sql
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 1
EXCEPT
SELECT "students"."id", "students"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."course_id" = 3;
```

### 运行结果

| 学生编号 | 姓名 |
|---|---|
| 1 | Alex Kim |
| 4 | Dana Yu |
| 6 | Fran Wu |
