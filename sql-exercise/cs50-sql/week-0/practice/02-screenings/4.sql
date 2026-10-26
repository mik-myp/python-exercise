-- 第 4 题：票价未定或不贵的有票场
-- 请在下方自行作答：
SELECT "language", "starts_on", "price", "seats_left"
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French')
  AND "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND "seats_left" > 0
ORDER BY "starts_on" ASC;
