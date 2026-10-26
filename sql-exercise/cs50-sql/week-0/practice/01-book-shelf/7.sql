-- 第 7 题：其他类别里的高分书概况
-- 请在下方自行作答：
SELECT "title", "genre", "rating"
FROM "books"
WHERE "genre" != 'fiction' AND "genre" != 'technology' AND "rating" >= 4.2
ORDER BY "rating" DESC, "pages" ASC;
