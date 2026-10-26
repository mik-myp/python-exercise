-- 第 8 题：两年以外的指定发行年待确认场
-- 请在下方自行作答：
SELECT "title", "release_year", "starts_on", "venue", "price", "seats_left"
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French')
  AND ("release_year" = '2019' OR "release_year" = 2023)
  AND "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND ("seats_left" IS NULL OR "seats_left" = 0)
  AND "starts_on" NOT BETWEEN '2024-01-01' AND '2025-12-31'
  AND "venue" != 'Hall C'
ORDER BY "release_year" ASC, "starts_on" ASC;
