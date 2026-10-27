-- 第 6 题：两个站点里下过雨的记录
-- 请在下方自行作答：
SELECT 
  COUNT(*),
  SUM("rain_mm"),
  ROUND(AVG("temp_c"), 2),
  ROUND(AVG("wind_kmh"), 1),
  MIN("temp_c"),
  MAX("wind_kmh"),
  ROUND(MAX("temp_c") - MIN("temp_c"), 1)
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Hill')
  AND "rain_mm" > 0
  AND "temp_c" IS NOT NULL
  AND "wind_kmh" IS NOT NULL;