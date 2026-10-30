-- 方法选择专项 第 3 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 主结构选什么？（子查询 / 连接 / 集合 / 分组 / 组合）
-- 3. 为什么不用另外的结构？
--
-- 你的回答（写短语即可；第 2 问要写出你选的结构，第 3 问写一句话理由）：
-- 1. 课程的平均成绩
-- 2. 分组
-- 3. 因为需要按课程进行统计
-- 请在下方自行作答：
SELECT
  "courses"."id",
  "courses"."name",
  ROUND(AVG("enrollments"."grade"), 2)
FROM "courses"
JOIN "enrollments" ON "enrollments"."course_id" = "courses"."id"
WHERE "enrollments"."status" = 'completed'
  AND "enrollments"."grade" IS NOT NULL
GROUP BY "courses"."id", "courses"."name";
