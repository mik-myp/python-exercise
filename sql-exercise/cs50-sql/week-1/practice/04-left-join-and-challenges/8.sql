-- 第 8 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 有完成记录但成绩都未填的课程，已填成绩数要按 0 参与平均吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一个学期 + 该学期平均每门课的已填成绩记录数
-- 2. 学期和平均数量
-- 3. 需要
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT 
  "term",
  ROUND(AVG("completed_records"), 2)
FROM (
  SELECT "term", "course_id", COUNT("grade") AS "completed_records"
  FROM "enrollments"
  WHERE "status" = 'completed'
  GROUP BY "term", "course_id"
)
GROUP BY "term";