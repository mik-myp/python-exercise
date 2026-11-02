-- 方法选择专项 第 4 题
-- 需求确认（先根据题面回答；不确定可写“不确定”）：
-- 1. 结果中的一行代表什么？
-- 2. 主结构选什么？（子查询 / 连接 / 集合 / 分组 / 组合）
-- 3. 为什么不用另外的结构？
--
-- 你的回答（写短语即可；第 2 问要写出你选的结构，第 3 问写一句话理由）：
-- 1. 一个学生
-- 2. 集合
-- 3. 输出只碰 students 字段 → 不用 JOIN；无分组统计 → 不用分组；"和 / 从未"正好对应 INTERSECT / EXCEPT 的语义
-- 请在下方自行作答：
SELECT 
  "students"."id",
  "students"."name"
FROM "students"
WHERE "students"."id" IN (
  SELECT 
    "enrollments"."student_id"
  FROM "enrollments"
  WHERE "enrollments"."status" = 'completed'
    AND "enrollments"."course_id" = (
    SELECT 
      "courses"."id"
    FROM "courses"
    WHERE "courses"."name" = 'SQL Basics'
  ) 
  INTERSECT
  SELECT 
    "enrollments"."student_id"
  FROM "enrollments"
  WHERE "enrollments"."status" = 'completed'
    AND "enrollments"."course_id" = (
    SELECT 
      "courses"."id"
    FROM "courses"
    WHERE "courses"."name" = 'Python Lab'
  )
  EXCEPT
  SELECT 
    "enrollments"."student_id"
  FROM "enrollments"
  WHERE "enrollments"."status" = 'completed'
    AND "enrollments"."course_id" = (
    SELECT 
      "courses"."id"
    FROM "courses"
    WHERE "courses"."name" = 'Data Ethics'
  )
)