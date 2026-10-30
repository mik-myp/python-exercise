-- 第 2 题：一位作者的书
-- 请在下方自行作答：
SELECT "title", "published_year", "pages"
FROM "books"
WHERE "author" = 'Lee Park'
ORDER BY "published_year" DESC, "pages" ASC;
