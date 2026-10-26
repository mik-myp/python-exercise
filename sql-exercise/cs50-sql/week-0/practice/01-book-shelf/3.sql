-- 第 3 题：较新而且较厚的书
-- 请在下方自行作答：
SELECT "title", "published_year", "pages"
FROM "books"
WHERE "published_year" >= 2020 AND "pages" >= 240
ORDER BY "published_year" DESC, "pages" DESC;
