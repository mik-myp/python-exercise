-- 第 5 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 本题要统计完成记录数，还是不同学生人数？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 春季的一门课
-- 2. 课程编号、课程名和数量
-- 3. 完成记录数
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  COUNT("enrollments"."status")
FROM "enrollments"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."status" = 'completed'
  AND "enrollments"."term" = '2025-Spring'
GROUP BY   "courses"."id", "courses"."name";