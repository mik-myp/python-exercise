-- 第 6 题：请在下方自行作答：
SELECT
  DISTINCT "title"
FROM "screenings"
WHERE "starts_on" IS NOT NULL
  AND "language" = 'English';


SELECT
  COUNT(*),
  COUNT(DISTINCT "title")
FROM "screenings"
WHERE "starts_on" IS NOT NULL
  AND "language" = 'English';