-- 第 3 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 统计后，完成记录数少于三条的学生要保留吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一名学生
-- 2. 学生编号和完成记录数
-- 3. 不保留
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "enrollments"."student_id",
  COUNT("enrollments"."status")
FROM "enrollments"
WHERE "enrollments"."status" = 'completed'
GROUP BY "enrollments"."student_id"
HAVING COUNT("enrollments"."status") >= 3;