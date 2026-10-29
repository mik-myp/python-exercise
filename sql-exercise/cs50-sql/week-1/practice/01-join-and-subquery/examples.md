# 示例题

示例展示完整推理和 SQL，不对应任何编号独立练习的答案。

## 示例 1：先取得多个候选课程编号

对应独立练习：第 1 题。

### 查询目标

找出在 `2025-Spring` 完成 `Python Lab` 或 `Data Ethics` 的学生编号，每名学生只出现一次。

### 结果中的一行

一行是一名完成任一指定课程的学生，只需要学生编号。一名学生完成两门课时也不能重复出现。

### 方法选择

课程名在 `courses`，完成记录在 `enrollments`。先取得两门课的候选编号，再用编号集合筛选选课记录。子查询会返回多个编号，因此应使用 `IN`，不能使用只接受单值的 `=`。

### 从哪里出发与条件位置

从 `enrollments` 出发，学期和完成状态筛选选课行；课程名条件放在子查询中。若改为直接连接课程表，学生 1 完成两门课会产生两条记录，需要额外去重。

### 示例 SQL

```sql
SELECT DISTINCT "student_id"
FROM "enrollments"
WHERE "term" = '2025-Spring'
  AND "status" = 'completed'
  AND "course_id" IN (
    SELECT "id"
    FROM "courses"
    WHERE "name" IN ('Python Lab', 'Data Ethics')
  );
```

### 运行结果

```text
1
2
4
```

## 示例 2：把同一学生的两条选课记录配成一行

对应独立练习：第 2 题。

### 查询目标

比较同一学生在 `2024-Fall` 的 `Python Lab` 与 `SQL Basics` 成绩，找出两门成绩相同的学生。写出学生编号和两门成绩；只比较完成且成绩已填写的记录。

### 结果中的一行

一行是一名学生的两门课成绩对照。输入是两条选课记录，输出则把这两条记录配到同一行，不再是“一条选课记录一行”。

### 方法选择

两门课的成绩都在 `enrollments`，但位于不同记录。把同一张表使用两次，并为两侧设置不同别名：一侧只取 Python Lab，另一侧只取 SQL Basics，再按学生编号配对。

### 从哪里出发与条件位置

从 Python 侧的 `enrollments` 出发，连接 SQL 侧的 `enrollments`。连接条件负责匹配同一学生；两侧分别限定学期、课程和完成状态，最后比较两侧成绩。空成绩不参与比较。

### 示例 SQL

```sql
SELECT
  "python"."student_id",
  "python"."grade" AS "python_grade",
  "sql"."grade" AS "sql_grade"
FROM "enrollments" AS "python"
JOIN "enrollments" AS "sql"
  ON "sql"."student_id" = "python"."student_id"
WHERE "python"."term" = '2024-Fall'
  AND "sql"."term" = '2024-Fall'
  AND "python"."status" = 'completed'
  AND "sql"."status" = 'completed'
  AND "python"."course_id" = (
    SELECT "id" FROM "courses" WHERE "name" = 'Python Lab'
  )
  AND "sql"."course_id" = (
    SELECT "id" FROM "courses" WHERE "name" = 'SQL Basics'
  )
  AND "python"."grade" IS NOT NULL
  AND "sql"."grade" IS NOT NULL
  AND "python"."grade" = "sql"."grade";
```

### 运行结果

| 学生编号 | Python Lab 成绩 | SQL Basics 成绩 |
|---|---:|---:|
| 6 | 80 | 80 |

## 示例 3：把另一张表的字段配到结果中

对应独立练习：第 3、4 题。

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

## 示例 4：需要学生字段，但不保留选课明细

对应独立练习：第 5、6 题。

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
