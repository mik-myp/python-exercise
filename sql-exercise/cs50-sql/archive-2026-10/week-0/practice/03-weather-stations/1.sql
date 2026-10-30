-- 第 1 题：两个站点的观测明细
-- 请在下方自行作答：
SELECT "id", "station", "observed_on", "temp_c", "condition"
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Hill')
  AND "observed_on" BETWEEN '2026-10-01' AND '2026-10-04'
  AND "temp_c" IS NOT NULL
  AND ("condition" = 'clear' OR "condition" = 'rain')
ORDER BY "observed_on" ASC, "temp_c" DESC;