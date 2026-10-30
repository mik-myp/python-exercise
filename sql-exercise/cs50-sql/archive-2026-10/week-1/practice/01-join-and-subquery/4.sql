-- 第 4 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 结果只保留完成记录，还是完成和退课记录都保留？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：学生在2024-Fall的选课记录
-- 2. 输出列：学生编号、学生姓名和课程名
-- 3. 完成和退课记录都保留
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name",
  "courses"."name"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."term" = '2024-Fall';