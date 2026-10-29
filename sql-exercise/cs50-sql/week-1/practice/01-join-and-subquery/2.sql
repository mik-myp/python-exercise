-- 第 2 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 两门课的成绩来自同一条选课记录，还是同一学生的两条记录？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：Python Lab 成绩更高的学生
-- 2. 输出列：学生编号、Python Lab 成绩和 SQL Basics 成绩
-- 3. 同一学生的两条记录
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：

SELECT 
  "python"."student_id",
  "python"."grade" AS "python_grade", 
  "sql"."grade" AS "sql_grade"
FROM "enrollments" AS "python"
JOIN "enrollments" AS "sql" ON "sql"."student_id" = "python"."student_id"
WHERE "python"."term" = '2024-Fall'
  AND "sql"."term" = '2024-Fall'
  AND "python"."status" = 'completed'
  AND "sql"."status" = 'completed'
  AND "python"."grade" IS NOT NULL
  AND "sql"."grade" IS NOT NULL
  AND "python"."course_id" = (
    SELECT 
      "courses"."id"
    FROM "courses"
    WHERE "courses"."name" = 'Python Lab'
  )
  AND "sql"."course_id" = (
    SELECT 
      "courses"."id"
    FROM "courses"
    WHERE "courses"."name" = 'SQL Basics'
  )
  AND "python"."grade" > "sql"."grade";
