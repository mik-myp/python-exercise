-- 第 4 题：两个站点里不是雨天的概况
-- 请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT("wind_kmh"),
  COUNT(DISTINCT "observed_on"), 
  ROUND(AVG("temp_c"), 2),
  SUM("rain_mm"),
  MIN("wind_kmh"),
  MAX("wind_kmh")
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Ridge')
  AND "observed_on" BETWEEN '2026-10-01' AND '2026-10-03'
  AND ("condition" NOT LIKE '%rain%')
  AND "temp_c" IS NOT NULL;