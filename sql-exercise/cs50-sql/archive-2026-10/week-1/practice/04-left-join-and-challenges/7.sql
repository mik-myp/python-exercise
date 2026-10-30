-- 第 7 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 在某学期没有完成记录的学生，要参与该学期的平均吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：每个学期平均每名学生的完成记录数
-- 2. 输出列：学期和平均数量
-- 3. 不参与
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT 
  "term",
  ROUND(AVG("completed_records"), 2)
FROM (
  SELECT 
    "term", 
    "student_id", 
    COUNT(*) AS "completed_records"
  FROM "enrollments"
  WHERE "status" = 'completed'
  GROUP BY "term", "student_id"
)
GROUP BY "term"
