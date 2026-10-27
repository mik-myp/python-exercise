-- 第 1 题：2024 年还能买的低价场
-- 请在下方自行作答：
SELECT "starts_on", "language", "venue", "price"
FROM "screenings"
WHERE "starts_on" BETWEEN '2024-01-01' AND '2024-12-31' 
  AND "price" <= 30 
  AND "seats_left" > 0 
  AND "language" != 'Korean'
ORDER BY "price" ASC, "seats_left" DESC
LIMIT 3;
