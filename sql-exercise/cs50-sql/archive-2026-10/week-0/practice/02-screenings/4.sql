-- 第 4 题：票价和余票都还要确认
-- 请在下方自行作答：
SELECT "starts_on", "language", "price", "seats_left"
FROM "screenings"
WHERE "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND ("seats_left" IS NULL OR "seats_left" = 0)
ORDER BY "starts_on" ASC;
