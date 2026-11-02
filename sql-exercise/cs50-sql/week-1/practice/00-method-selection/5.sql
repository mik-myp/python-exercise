-- 方法选择专项 第 5 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 主结构选什么？（子查询 / 连接 / 集合 / 分组 / 组合）
-- 3. 并列第一要都保留，还是只保留一个？
--
-- 你的回答（写短语即可；第 2 问要写出你选的结构，第 3 问写一句话理由）：
-- 1. 一名学生
-- 2. JOIN（拿姓名）+ 子查询（算最高分）
-- 3. 都保留：靠的是 grade = 最大值 把所有并列的行都留下
-- 请在下方自行作答：
SELECT
  "students"."id",
  "students"."name",
  "enrollments"."grade"
FROM "enrollments"
JOIN "students" ON "students"."id" = "enrollments"."student_id"
WHERE "enrollments"."term" = '2024-Fall'
  AND "enrollments"."status" = 'completed'
  AND "enrollments"."grade" IS NOT NULL
  AND "enrollments"."grade" = (
    SELECT
      MAX("enrollments"."grade")
    FROM "enrollments"
    WHERE "enrollments"."term" = '2024-Fall'
      AND "enrollments"."status" = 'completed'
      AND "enrollments"."grade" IS NOT NULL
  );
