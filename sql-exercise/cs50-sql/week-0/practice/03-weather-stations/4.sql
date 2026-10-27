-- 第 4 题：某一天的计数与平均
-- 请在下方自行作答：
SELECT 
  COUNT(*), 
  COUNT("wind_kmh"), 
  ROUND(AVG("wind_kmh"), 1), 
  ROUND(AVG("temp_c"), 2)
FROM "readings"
WHERE "observed_on" = '2026-10-02';