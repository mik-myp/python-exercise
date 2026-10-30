-- cyberchase/13：请在下方自行作答：
SELECT 
  "title",
  "topic",
  "air_date"
FROM "episodes"
WHERE (("air_date" BETWEEN '2018-01-01' AND '2018-12-31') OR ("air_date" BETWEEN '2023-01-01' AND '2023-12-31'))
  AND "topic" IS NOT NULL
ORDER BY "air_date" ASC, "title" ASC;