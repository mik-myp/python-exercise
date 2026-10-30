-- 第 2 题：有雨且知道温度和风速
-- 请在下方自行作答：
SELECT 
  "id", 
  "station", 
  "temp_c", 
  ROUND(("temp_c" * 1.8 + 32), 1) AS "temp_f"
FROM "readings"
WHERE "condition" = 'rain'
  AND "temp_c" IS NOT NULL
  AND "wind_kmh" IS NOT NULL
ORDER BY "id" ASC;