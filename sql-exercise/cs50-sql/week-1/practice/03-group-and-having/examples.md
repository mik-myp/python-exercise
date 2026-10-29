# 示例题

示例展示完整推理和 SQL，不对应任何编号独立练习的答案。

## 示例 1：先确定一组和结果一行

对应独立练习：第 1、2 题。

### 查询目标

统计 `2024-Fall` 每门课的完成记录数和已填成绩数。

### 结果中的一行

一行是一门课程的统计结果。组内的每一行则是一条完成记录；两种“一行”不能混淆。

### 方法选择

需要把多行完成记录收拢为每门课一行，因此按 `course_id` 分组。`COUNT(*)` 数组内全部完成记录，`COUNT(grade)` 只数成绩非空的记录。

### 从哪里出发与条件位置

从 `enrollments` 出发即可，不需要课程名。学期和完成状态先筛选参与统计的输入行，再按课程分组。

### 示例 SQL

```sql
SELECT
  "course_id",
  COUNT(*) AS "completed_records",
  COUNT("grade") AS "graded_records"
FROM "enrollments"
WHERE "term" = '2024-Fall'
  AND "status" = 'completed'
GROUP BY "course_id";
```

### 运行结果

| 课程编号 | 完成记录数 | 已填成绩数 |
|---|---:|---:|
| 1 | 4 | 3 |
| 2 | 4 | 4 |
| 3 | 1 | 1 |

课程 1 的两种计数不同，因为 Beth Fox 的完成记录没有成绩，但它仍然是完成记录。

如果结果还要区分学期，一组就应改成“一门课在一个学期”，`term` 同时成为输出列和分组字段；不能把不同学期的同一课程合成一组。

## 示例 2：先筛输入行，再筛统计后的组

对应独立练习：第 3、4 题。

### 查询目标

不限学期，统计每门课的完成记录数，只保留至少有三条完成记录的课程。

### 结果中的一行

一行是一门课程及其完成记录数。“至少三条”判断的是分组后的数量，不是某一条原始选课记录。

### 方法选择

先按课程分组并计数，再用 `HAVING` 筛选组。`WHERE` 负责分组前的完成状态，`HAVING` 负责分组后的记录数，二者不能互换。

### 从哪里出发与条件位置

从完成记录出发。`WHERE status = 'completed'` 决定哪些行进入各组；`HAVING COUNT(*) >= 3` 决定哪些课程组留在结果中。

### 示例 SQL

```sql
SELECT "course_id", COUNT(*) AS "completed_records"
FROM "enrollments"
WHERE "status" = 'completed'
GROUP BY "course_id"
HAVING COUNT(*) >= 3;
```

### 运行结果

| 课程编号 | 完成记录数 |
|---|---:|
| 1 | 5 |
| 2 | 7 |

## 示例 3：给分组结果补上课程名

对应独立练习：第 5、6 题。

### 查询目标

统计 `2024-Fall` 每门课的完成记录数，输出课程编号、课程名和数量。

### 结果中的一行

一行仍是一门课程的统计结果。增加课程名不应把一门课拆成多行。

### 方法选择

完成记录需要按课程分组，课程名只在 `courses`，所以先按课程编号连接，再按同一个课程编号分组。连接只是补字段，统计单位仍是课程。

### 从哪里出发与条件位置

从 `enrollments` 出发，按 `course_id = courses.id` 配上课程名。学期和完成状态在分组前筛选；连接前后都应先确认行数没有意外变化。

### 示例 SQL

```sql
SELECT
  "courses"."id",
  "courses"."name",
  COUNT(*) AS "completed_records"
FROM "enrollments"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
GROUP BY "courses"."id";
```

### 运行结果

| 课程编号 | 课程名 | 完成记录数 |
|---|---|---:|
| 1 | SQL Basics | 4 |
| 2 | Python Lab | 4 |
| 3 | Data Ethics | 1 |
