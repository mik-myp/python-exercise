-- 第 3 题：两年以外还能买的场次
-- 请在下方自行作答：
SELECT "title", "starts_on", "venue", "price", "seats_left"
FROM "screenings"
WHERE "starts_on" IS NOT NULL
  AND "starts_on" NOT BETWEEN '2024-01-01' AND '2025-12-31'
  AND "price" IS NOT NULL
  AND "price" <= 30 
  AND "seats_left" > 0
  AND "language" != 'Korean'
ORDER BY "starts_on" ASC;
