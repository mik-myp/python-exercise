-- views/10：请在下方自行作答：
SELECT 
  "english_title" AS "Print Title",
  "brightness",
  "entropy"
FROM "views"
WHERE "artist" = 'Hokusai'
  AND "brightness" >= 0.5
ORDER BY "entropy" DESC, "english_title" ASC
LIMIT 5;