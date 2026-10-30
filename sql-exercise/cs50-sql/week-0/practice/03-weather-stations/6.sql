-- 第 6 题：请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT("temp_c"),
  SUM("rain_mm"),
  ROUND(AVG("temp_c"), 1)
FROM "readings"
WHERE "station" = 'Desert';