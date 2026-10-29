-- 第 3 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 只完成其中一门课的学生，要保留吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表： 2024-Fall 同时完成 SQL Basics 和 Python Lab 的学生
-- 2. 输出列：学生编号和姓名
-- 3. 不会
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name"
FROM "students"
WHERE "students"."id" IN (
  SELECT "enrollments"."student_id"
  FROM "enrollments"
  WHERE "enrollments"."term" = '2024-Fall'
    AND "enrollments"."status" = 'completed'
    AND "enrollments"."course_id" = (
      SELECT "courses"."id"
      FROM "courses"
      WHERE "courses"."name" = 'SQL Basics'
    )
)
INTERSECT
SELECT
  "students"."id",
  "students"."name"
FROM "students"
WHERE "students"."id" IN (
  SELECT "enrollments"."student_id"
  FROM "enrollments"
  WHERE "enrollments"."term" = '2024-Fall'
    AND "enrollments"."status" = 'completed'
    AND "enrollments"."course_id" = (
      SELECT "courses"."id"
      FROM "courses"
      WHERE "courses"."name" = 'Python Lab'
    )
)