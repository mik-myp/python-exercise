-- 第 3 题：近年出版的短书前三本
-- 请在下方自行作答：
SELECT 
  "title", 
  "published_year", 
  "pages"
FROM "books"
WHERE "published_year" BETWEEN 2019 AND 2022 
  AND "pages" < 220
ORDER BY "published_year" ASC, "pages" ASC
LIMIT 3;
