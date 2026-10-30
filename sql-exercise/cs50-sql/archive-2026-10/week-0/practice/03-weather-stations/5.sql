-- 第 5 题：有雨观测的降雨和温差
-- 请在下方自行作答：
SELECT 
  SUM("rain_mm"),
  ROUND(AVG("rain_mm"), 2),
  ROUND(MAX("temp_c") - MIN("temp_c"), 1)
FROM "readings"
WHERE "condition" = 'rain'
  AND "temp_c" IS NOT NULL
  AND "wind_kmh" IS NOT NULL
ORDER BY "id" ASC;