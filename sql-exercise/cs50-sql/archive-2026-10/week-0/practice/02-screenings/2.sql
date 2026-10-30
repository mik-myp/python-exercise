-- 第 2 题：票价已定的英法语有票场
-- 请在下方自行作答：
SELECT "language", "starts_on", "price", "seats_left", (30 - "price") AS "price_gap"
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French') 
  AND "starts_on" IS NOT NULL 
  AND "price" IS NOT NULL AND "price" <= 30
  AND "seats_left" > 0
ORDER BY "starts_on" ASC
LIMIT 5;
