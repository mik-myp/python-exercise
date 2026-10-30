-- 第 2 题：请在下方自行作答：
SELECT
  "language",
  "starts_on",
  "price"
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French')
  AND "starts_on" IS NOT NULL
  AND "price" IS NOT NULL
ORDER BY "starts_on" ASC
LIMIT 5;