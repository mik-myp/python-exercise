# 示例题

示例展示完整推理和 SQL，不对应任何编号独立练习的答案。

## 示例 1：先取得候选课程编号

### 查询目标

找出在 `2024-Fall` 完成 `SQL Basics` 的学生编号。

### 结果中的一行

一行是一名完成该课程的学生，这里只需要学生编号，不需要课程名或学生姓名。

### 方法选择

课程名在 `courses`，完成记录在 `enrollments`。可以先把课程名转换成一个候选课程编号，再用编号筛选选课记录；不需要把两张表的字段拼到结果中。

### 从哪里出发与条件位置

从 `enrollments` 出发，因为最终结果来自完成记录。学期和完成状态筛选选课行；课程名只用于子查询取得编号。`IN` 可以容纳一个或多个候选编号，不像 `=` 那样要求子查询最多一行。

### 示例 SQL

```sql
SELECT "student_id"
FROM "enrollments"
WHERE "term" = '2024-Fall'
  AND "status" = 'completed'
  AND "course_id" IN (
    SELECT "id"
    FROM "courses"
    WHERE "name" = 'SQL Basics'
  );
```

### 运行结果

```text
1
2
4
6
```

## 示例 2：把另一张表的字段配到结果中

### 查询目标

列出 `2024-Fall` 每条完成记录的学生编号、学生姓名和课程编号。

### 结果中的一行

一行仍是一条完成记录，只是多了一个学生姓名。不是一名学生一行，也不是一门课程一行。

### 方法选择

学生姓名只在 `students`，选课记录在 `enrollments`。需要把两张表的字段配成结果行，因此按学生编号连接，而不是只取得候选编号。

### 从哪里出发与条件位置

从 `enrollments` 出发可以保留“一条选课记录一行”的粒度，再按 `student_id = students.id` 配上姓名。学期和完成状态放在连接后的行筛选中；本例没有分组，不需要 `HAVING`。

### 示例 SQL

```sql
SELECT
  "enrollments"."student_id",
  "students"."name",
  "enrollments"."course_id"
FROM "enrollments"
JOIN "students"
  ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed';
```

### 运行结果

| 学生编号 | 姓名 | 课程编号 |
|---|---|---:|
| 1 | Alex Kim | 1 |
| 1 | Alex Kim | 2 |
| 2 | Beth Fox | 1 |
| 2 | Beth Fox | 3 |
| 3 | Alex Kim | 2 |
| 4 | Dana Yu | 1 |
| 5 | Evan Li | 2 |
| 6 | Fran Wu | 1 |
| 6 | Fran Wu | 2 |

一名学生有两条完成记录时出现两行，这是结果粒度决定的，不是错误重复。

## 示例 3：需要学生字段，但不保留选课明细

### 查询目标

不限学期，找出完成过 `Data Ethics` 的学生编号和姓名，每名学生只出现一次。

### 结果中的一行

一行是一名学生，不是一条选课记录。即使一名学生在多个学期有匹配记录，也只保留一次。

### 方法选择

结果需要 `students` 的编号和姓名，所以外层从 `students` 出发。是否完成过课程是另一个候选名单问题，可以用选课记录中的学生编号子查询来筛选。若直接连接多条选课记录，一名学生可能出现多行，还需要额外去重。

### 从哪里出发与条件位置

外层只负责输出学生；子查询负责限定完成状态和课程编号。两个条件分别作用于选课记录和学生，不需要把选课字段放进外层结果。

### 示例 SQL

```sql
SELECT "id", "name"
FROM "students"
WHERE "id" IN (
  SELECT "student_id"
  FROM "enrollments"
  WHERE "status" = 'completed'
    AND "course_id" IN (
      SELECT "id"
      FROM "courses"
      WHERE "name" = 'Data Ethics'
    )
);
```

### 运行结果

| 学生编号 | 姓名 |
|---|---|
| 1 | Alex Kim |
| 2 | Beth Fox |
