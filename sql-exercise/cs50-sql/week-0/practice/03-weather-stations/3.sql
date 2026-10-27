-- 第 3 题：不是雨天的已知天气观测
-- 请在下方自行作答：
SELECT "id", "station", "condition", "temp_c", "wind_kmh"
FROM "readings"
WHERE ("station" = 'Harbor' OR "station" = 'Ridge')
  AND "observed_on" BETWEEN '2026-10-01' AND '2026-10-03'
  AND "condition" IS NOT NULL
  AND "condition" NOT LIKE '%rain%'
  AND "temp_c" IS NOT NULL
ORDER BY "id" ASC;