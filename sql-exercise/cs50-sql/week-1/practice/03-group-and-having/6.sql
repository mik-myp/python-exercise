-- 第 6 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 同一学生跨学期重复完成同一门课，要计几次？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一门课（每行是“课程 + 它的不同完成学生数”）
-- 2. 课程编号、课程名和学生数
-- 3. 一次
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  COUNT(DISTINCT "enrollments"."student_id")
FROM "enrollments"
JOIN "courses" ON "courses"."id" = "enrollments"."course_id"
WHERE "enrollments"."status" = 'completed'
GROUP BY   "courses"."id", "courses"."name";