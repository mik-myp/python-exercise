# 示例题

示例展示完整推理和 SQL，不对应任何编号独立练习的答案。

## 示例 1：保留没有匹配记录的课程

对应独立练习：第 1、2、6 题。

### 查询目标

不限学期，统计每门课的完成记录数；没有完成记录的课程也保留为 0。

### 结果中的一行

一行是一门课程，包括没有任何匹配选课记录的课程。

### 方法选择

结果要求保留全部课程，因此从 `courses` 出发使用 `LEFT JOIN`。`COUNT(enrollments.student_id)` 只数实际匹配的记录；无匹配时该列为 NULL，计数为 0。

### 从哪里出发与条件位置

左表是必须全部保留的 `courses`。完成状态放在连接的 `ON` 中，使不匹配的课程仍然留下；如果把它放到 `WHERE`，无匹配课程会因 NULL 比较不成立而被排除。

### 示例 SQL

```sql
SELECT
  "courses"."id",
  "courses"."name",
  COUNT("enrollments"."student_id") AS "completed_records"
FROM "courses"
LEFT JOIN "enrollments"
  ON "enrollments"."course_id" = "courses"."id"
  AND "enrollments"."status" = 'completed'
GROUP BY "courses"."id";
```

### 运行结果

| 课程编号 | 课程名 | 完成记录数 |
|---|---|---:|
| 1 | SQL Basics | 5 |
| 2 | Python Lab | 7 |
| 3 | Data Ethics | 2 |
| 4 | Open Seminar | 0 |

## 示例 2：条件位置决定零记录能否留下

对应独立练习：第 3、4 题。

### 查询目标

统计每名学生 `2025-Spring` 已填写成绩的完成记录数，没有匹配记录的学生保留为 0。

### 结果中的一行

一行是一名学生。学生即使没有符合条件的记录，也仍然占一行。

### 方法选择

从 `students` 左连接选课记录。学期、完成状态和成绩非空都描述“什么记录可以匹配”，因此都放在 `ON` 中，而不是用 `WHERE` 删除左表保留下来的空关联行。

### 从哪里出发与条件位置

`ON` 先限定可匹配的选课记录；`COUNT` 再数每名学生实际匹配的记录。若将成绩条件移到 `WHERE`，没有已填成绩记录的学生会整行消失。

### 示例 SQL

```sql
SELECT
  "students"."id",
  "students"."name",
  COUNT("enrollments"."course_id") AS "graded_records"
FROM "students"
LEFT JOIN "enrollments"
  ON "enrollments"."student_id" = "students"."id"
  AND "enrollments"."term" = '2025-Spring'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."grade" IS NOT NULL
GROUP BY "students"."id";
```

### 运行结果

| 学生编号 | 姓名 | 已填成绩记录数 |
|---|---|---:|
| 1 | Alex Kim | 1 |
| 2 | Beth Fox | 1 |
| 3 | Alex Kim | 1 |
| 4 | Dana Yu | 1 |
| 5 | Evan Li | 0 |
| 6 | Fran Wu | 0 |
| 7 | Gale Xu | 0 |

## 示例 3：先分组计数，再找出最大计数的所有组

对应独立练习：第 5 题。

### 查询目标

在 `2024-Fall` 的完成记录中，找出完成记录数最多的所有学生，并列都保留。

### 结果中的一行

一行是一名达到最大完成记录数的学生，而不是一名学生的全部选课明细。

### 方法选择

先按学生分组计数，再让每组的数量等于所有组中的最大数量。子查询先得到各组数量，通过降序和 `LIMIT 1` 取出最大值；外层 `HAVING` 保留所有达到该值的组，因此不会丢掉并列者。

### 从哪里出发与条件位置

外层和求最大值的子查询使用相同的学期与完成状态。分组前的记录筛选放在 `WHERE`，组计数比较放在 `HAVING`。

### 中间统计表

| 学生编号 | 完成记录数 |
|---|---:|
| 1 | 2 |
| 2 | 2 |
| 3 | 1 |
| 4 | 1 |
| 5 | 1 |
| 6 | 2 |

最大数量是 2，编号 1、2、6 都达到该值。

### 示例 SQL

```sql
SELECT
  "students"."id",
  "students"."name",
  COUNT(*) AS "completed_records"
FROM "students"
JOIN "enrollments" ON "enrollments"."student_id" = "students"."id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
GROUP BY "students"."id"
HAVING COUNT(*) = (
  SELECT COUNT(*)
  FROM "enrollments"
  WHERE "term" = '2024-Fall'
    AND "status" = 'completed'
  GROUP BY "student_id"
  ORDER BY COUNT(*) DESC
  LIMIT 1
);
```

### 运行结果

| 学生编号 | 姓名 | 完成记录数 |
|---|---|---:|
| 1 | Alex Kim | 2 |
| 2 | Beth Fox | 2 |
| 6 | Fran Wu | 2 |

## 示例 4：把每组统计结果作为外层输入

对应独立练习：第 7、8 题。

### 查询目标

分别统计两个学期内，平均每门课有多少条完成记录，保留 2 位小数。

### 结果中的一行

最终结果一行是一个学期。它的输入不是原始选课记录，而是“该学期每门课的完成记录数”。

### 方法选择

需要两层统计：内层先按学期和课程得到每门课数量，外层再按学期对这些数量求平均。`FROM` 子查询把内层统计表命名为 `per_course`，外层只能使用这张中间表的字段。

### 从哪里出发与条件位置

内层先筛选完成状态并分组；外层不再处理学期、课程或成绩，只对中间结果按学期分组。两层分别有自己的结果粒度。

### 中间统计表

| 学期 | 课程编号 | 完成记录数 |
|---|---|---:|
| 2024-Fall | 1 | 4 |
| 2024-Fall | 2 | 4 |
| 2024-Fall | 3 | 1 |
| 2025-Spring | 1 | 1 |
| 2025-Spring | 2 | 3 |
| 2025-Spring | 3 | 1 |

### 示例 SQL

```sql
SELECT
  "term",
  ROUND(AVG("completed_records"), 2) AS "average_per_course"
FROM (
  SELECT "term", "course_id", COUNT(*) AS "completed_records"
  FROM "enrollments"
  WHERE "status" = 'completed'
  GROUP BY "term", "course_id"
) AS "per_course"
GROUP BY "term";
```

### 运行结果

| 学期 | 平均每门课完成记录数 |
|---|---:|
| 2024-Fall | 3.00 |
| 2025-Spring | 1.67 |
