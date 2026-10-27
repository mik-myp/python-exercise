-- 第 7 题：三个站点、不是多云
-- 请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT(DISTINCT "observed_on"),
  ROUND(AVG("temp_c"), 2),
  SUM("rain_mm"),
  ROUND(AVG("wind_kmh"), 1),
  MAX("wind_kmh"),
  MIN("temp_c"),
  ROUND(MAX("temp_c") - MIN("temp_c"), 1)
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Hill' OR "station" = 'Valley')
  AND "observed_on" BETWEEN '2026-10-01' AND '2026-10-03'
  AND "condition" != 'cloudy'
  AND "temp_c" IS NOT NULL
  AND "wind_kmh" IS NOT NULL;