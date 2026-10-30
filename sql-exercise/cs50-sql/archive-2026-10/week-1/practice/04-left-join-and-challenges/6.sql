-- 第 6 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 一门课没有任何选课记录时，也不能漏掉吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：2024-Fall 没有任何完成记录的课程
-- 2. 输出列：课程编号、课程名和完成记录数
-- 3. 不能
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  COUNT("enrollments"."student_id")
FROM "courses"
LEFT JOIN "enrollments" ON "enrollments"."course_id" = "courses"."id"
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."term" = '2024-Fall'
GROUP BY "courses"."id"
HAVING COUNT("enrollments"."student_id") = 0;