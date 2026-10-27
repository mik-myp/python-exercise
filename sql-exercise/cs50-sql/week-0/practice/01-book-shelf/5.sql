-- 第 5 题：作者已知的 SQL 书
-- 请在下方自行作答：
SELECT
  "title",
  "author",
  "pages",
  ROUND(("rating" / 5 * 100), 1) AS "rating_percent"
FROM "books"
WHERE "title" LIKE '%SQL%'
  AND "author" IS NOT NULL
ORDER BY "pages" ASC, "id" ASC;
