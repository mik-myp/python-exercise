-- 第 6 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 同一课程有多条选课记录时，要合并成一行吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：2025-Spring 的课程与学生选课记录
-- 2. 输出列：课程编号、课程名和学生编号
-- 3. 不要
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  "enrollments"."student_id"
FROM "enrollments"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."term" = '2025-Spring';