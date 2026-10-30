-- 第 4 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 统计后，完成记录数少于两条的课程要保留吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：2025-Spring 至少有两条完成记录的课程的完成记录数
-- 2. 输出列：课程编号和完成记录数
-- 3. 不保留
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "course_id",
  COUNT(*)
FROM "enrollments"
WHERE "status" = 'completed'
  AND "term" = '2025-Spring'
GROUP BY "course_id"
HAVING COUNT(*) >= 2;