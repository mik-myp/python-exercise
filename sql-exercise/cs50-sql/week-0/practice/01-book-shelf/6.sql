-- 第 6 题：请在下方自行作答：
SELECT 
  COUNT(*),
  COUNT(DISTINCT "author"),
  ROUND(AVG("rating"), 2),
  MAX("pages")
FROM "books"
WHERE "genre" != 'fiction' 
  AND "genre" != 'technology'
  AND "rating" >= 4.2;