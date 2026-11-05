-- dese/4：请在下方自行作答：
SELECT
  "schools"."city",
  COUNT("schools"."id")
FROM "schools"
WHERE "schools"."type" = 'Public School'
GROUP BY "schools"."city"
ORDER BY COUNT("schools"."id") DESC, "schools"."city" ASC
LIMIT 10;