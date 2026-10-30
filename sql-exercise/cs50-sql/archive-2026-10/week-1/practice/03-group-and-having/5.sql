-- 第 5 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 本题要统计完成记录数，还是不同学生人数？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：2025-Spring 每门课的完成记录
-- 2. 输出列：课程编号、课程名和数量
-- 3. 每门课的完成记录
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  COUNT(*)
FROM "enrollments"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."term" = '2025-Spring'
  AND "enrollments"."status" = 'completed'
GROUP BY "courses"."id";
