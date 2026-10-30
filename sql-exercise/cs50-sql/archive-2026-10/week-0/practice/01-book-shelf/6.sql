-- 第 6 题：其他类别里的高分书整体概况
-- 请在下方自行作答：
SELECT 
  COUNT(*), 
  COUNT(DISTINCT "author"), 
  ROUND(AVG("rating"), 2) AS "avg_rating", 
  MAX("pages")
FROM "books"
WHERE "genre" != 'fiction'
  AND "genre" != 'technology' 
  AND "rating" >= 4.2
ORDER BY "avg_rating" DESC;
