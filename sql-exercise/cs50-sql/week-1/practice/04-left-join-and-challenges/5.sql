-- 第 5 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 有多名学生并列最多时，要保留一名还是全部？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 达到最大已填成绩记录数的学生 + 对应数量
-- 2. 学生编号、姓名和数量
-- 3. 并列保留
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name",
  COUNT(*)
FROM "students"
JOIN "enrollments" ON "enrollments"."student_id" = "students"."id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."grade" IS NOT NULL
GROUP BY "students"."id", "students"."name"
HAVING COUNT(*) = (
  SELECT
    COUNT(*)
  FROM "enrollments"
  WHERE "enrollments"."term" = '2024-Fall'
    AND "enrollments"."status" = 'completed'
    AND "enrollments"."grade" IS NOT NULL
  GROUP BY "enrollments"."student_id"
  ORDER BY COUNT(*) DESC
  LIMIT 1
);
