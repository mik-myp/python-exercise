-- 第 4 题：评分或格位信息不完整的书
-- 请在下方自行作答：
SELECT "title", "rating", "shelf"
FROM "books"
WHERE "rating" IS NULL OR "shelf" IS NULL;


SELECT COUNT(*), COUNT("shelf")
FROM "books"
WHERE "rating" IS NULL OR "shelf" IS NULL;