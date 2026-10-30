-- 第 5 题：待确认场的整体概况
-- 请在下方自行作答：
SELECT COUNT(*), ROUND(AVG("price"), 2), MIN("seats_left"), MAX("seats_left")
FROM "screenings"
WHERE "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND ("seats_left" IS NULL OR "seats_left" = 0)
ORDER BY "starts_on" ASC;