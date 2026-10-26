-- 第 4 题：还没评分但已有格位的书
-- 请在下方自行作答：
SELECT "title", "published_year", "shelf"
FROM "books"
WHERE "rating" IS NULL AND "shelf" IS NOT NULL
ORDER BY "published_year" ASC, "id" ASC;
