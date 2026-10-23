-- 第 8 题：其他类别里的高分书
-- 请在下方自行作答：
SELECT "title", "genre", "rating"
FROM "books"
WHERE "genre" NOT IN ('fiction', 'technology') AND "rating" >= 4.2
ORDER BY "rating" DESC;