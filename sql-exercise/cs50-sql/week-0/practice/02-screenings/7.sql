-- 第 7 题：指定发行年的待确认场
-- 请在下方自行作答：
SELECT "title", "release_year", "starts_on", "price", "seats_left"
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French')
  AND ("release_year" = '2019' OR "release_year" = 2023)
  AND ("title" LIKE '%City%' OR "title" LIKE '%River%')
  AND "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND ("seats_left" IS NULL OR "seats_left" = 0)
ORDER BY "release_year" ASC, "starts_on" ASC
LIMIT 3;
