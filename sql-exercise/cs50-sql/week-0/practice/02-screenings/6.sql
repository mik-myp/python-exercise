-- 第 6 题：不是 Hall C 的英法语待确认场概况
-- 请在下方自行作答：
SELECT COUNT("language"), COUNT(DISTINCT "venue"), ROUND(AVG("price"), 2) AS "avg_price", MIN("seats_left"), MAX("seats_left")
FROM "screenings"
WHERE ("language" = 'English' OR "language" = 'French')
  AND "venue" != 'Hall C'
  AND "starts_on" IS NOT NULL
  AND ("price" IS NULL OR "price" <= 30)
  AND ("seats_left" IS NULL OR "seats_left" = 0)
ORDER BY "avg_price" DESC;
