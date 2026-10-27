-- 第 8 题：两类值得移架的书 -- 请在下方自行作答：
SELECT DISTINCT "title", "author", "genre", "pages", "rating"
FROM "books"
WHERE ( "author" IS NULL
  AND "pages" < 220 )
  OR ( "genre" != 'fiction'
  AND "genre" != 'technology'
  AND "rating" >= 4.2
  AND "pages" <= 240 )
ORDER BY "pages" ASC, "id" ASC;