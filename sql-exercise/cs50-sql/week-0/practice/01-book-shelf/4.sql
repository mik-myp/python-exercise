-- 第 4 题：请在下方自行作答：
SELECT 
  "title",
  "rating",
  "shelf"
FROM "books"
WHERE "rating" IS NULL OR "shelf" IS NULL;

SELECT 
  COUNT(*),
  COUNT("shelf")
FROM "books"
WHERE "rating" IS NULL OR "shelf" IS NULL;