-- 第 1 题：两个站点的温度整体概况
-- 请在下方自行作答：
SELECT 
  COUNT(*), 
  COUNT(DISTINCT "observed_on"), 
  ROUND(AVG("temp_c"), 2),
  SUM("rain_mm"),
  MAX("wind_kmh")
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Hill')
  AND "observed_on" BETWEEN '2026-10-01' AND '2026-10-04'
  AND "temp_c" IS NOT NULL
  AND ("condition" = 'clear' OR "condition" = 'rain');