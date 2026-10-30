-- players/10：请在下方自行作答：
SELECT 
  "first_name",
  "last_name",
  "height" AS "Height (inches)", 
  "debut"
FROM "players"
WHERE "debut" BETWEEN '2000-01-01' AND '2009-12-31'
  AND "height" >= 75
ORDER BY "height" DESC, "debut" ASC, "first_name" ASC, "last_name" ASC
LIMIT 10;