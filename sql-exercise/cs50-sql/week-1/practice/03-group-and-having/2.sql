-- 第 2 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 同一门课在两个学期的记录，要合并成一行还是分两行？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一个学期里的一门课
-- 2. 学期、课程编号、完成记录数和已填成绩数
-- 3. 两行
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "enrollments"."term",
  "enrollments"."course_id",
  COUNT(*),
  COUNT("enrollments"."grade")
FROM "enrollments"
WHERE "enrollments"."status" = 'completed'
GROUP BY "enrollments"."term", "enrollments"."course_id";