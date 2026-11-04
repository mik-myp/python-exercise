-- 第 3 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 没有已填成绩完成记录的学生，也要以数量 0 保留吗？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 学生 + 秋季已填成绩的完成记录数
-- 2. 学生编号、姓名和数量
-- 3. 保留
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name",
  COUNT("enrollments"."course_id")
FROM "students"
LEFT JOIN "enrollments" ON "enrollments"."student_id" = "students"."id"
  AND "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."grade" IS NOT NULL
GROUP BY "students"."id", "students"."name";