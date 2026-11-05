-- dese/5：请在下方自行作答：
SELECT
  "schools"."city",
  COUNT("schools"."id")
FROM "schools"
WHERE "schools"."type" = 'Public School'
GROUP BY "schools"."city"
HAVING COUNT("schools"."id") <= 3
ORDER BY COUNT("schools"."id") DESC, "schools"."city" ASC;