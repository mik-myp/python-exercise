-- dese/13：请在下方自行作答：
SELECT
  "districts"."name",
  COUNT("schools"."id") AS "Number of Schools"
FROM "districts"
JOIN "schools" ON "schools"."district_id" = "districts"."id"
WHERE "districts"."type" = 'Public School District'
  AND "schools"."type" = 'Public School'
GROUP BY "districts"."id", "districts"."name"
HAVING COUNT("schools"."id") >= 5
ORDER BY "Number of Schools" DESC, "districts"."name" ASC
LIMIT 10;