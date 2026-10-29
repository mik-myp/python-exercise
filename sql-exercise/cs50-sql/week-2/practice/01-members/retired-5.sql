-- 第 5 题：按等级统计
-- 请在下方自行作答：
SELECT
  "level",
  COUNT(*),
  COUNT("email"),
  SUM("credits")
FROM "members"
GROUP BY "level";