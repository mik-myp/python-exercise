-- 第 8 题：一个没有记录的站点
-- 请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT("temp_c"),
  SUM("rain_mm"),
  ROUND(AVG("temp_c"), 1),
  MIN("wind_kmh"),
  MAX("wind_kmh")
FROM "readings"
WHERE "station" = 'Desert';