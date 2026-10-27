-- 第 5 题：不是多云的观测概况
-- 请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT("rain_mm"),
  COUNT("wind_kmh"),
  COUNT(DISTINCT "station"), 
  ROUND(AVG("temp_c"), 2),
  SUM("rain_mm"),
  MAX("wind_kmh")
FROM "readings"
WHERE "observed_on" BETWEEN '2026-10-01' AND '2026-10-04'
  AND ("condition" != 'cloudy')
  AND "temp_c" IS NOT NULL;