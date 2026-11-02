-- 第 3 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 同一学生有两条完成记录时，可以在结果中出现两行吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一条完整记录
-- 2. 学生编号、学生姓名和课程编号
-- 3. 可以
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name",
  "enrollments"."course_id"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2025-Spring'
  AND "enrollments"."status" = 'completed';