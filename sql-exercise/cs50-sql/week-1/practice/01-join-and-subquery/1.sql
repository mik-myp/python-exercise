-- 第 1 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 需要输出哪些列？（照题面列出即可）
-- 3. 一名学生完成两门指定课程时，编号要出现一次还是两次？
--
-- 你的回答（写短语即可，不用解释原因）：
-- 1. 一行代表：一个在 2024-Fall 完成 SQL Basics 或 Python Lab 的学生
-- 2. 输出列：学生编号
-- 3. 一次
-- 表、起点和 SQL 方法不用在这里一次想清；卡住时按题号看 hints.md。
-- 请在下方自行作答：
SELECT 
	"students"."id", 
  "students"."name"
FROM "students"
WHERE "students"."id" IN (
	SELECT "enrollments"."student_id"
	FROM "enrollments"
	WHERE "enrollments"."course_id" IN (
		SELECT "courses"."id"
		FROM "courses"
		WHERE "courses"."name" = 'SQL Basics' OR "courses"."name" = 'Python Lab'
	) 
  AND "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
);