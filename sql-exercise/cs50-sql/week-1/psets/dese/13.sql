SELECT "districts"."name", COUNT("schools"."id") AS "Number of Schools"
FROM "districts"
JOIN "schools" ON "schools"."district_id" = "districts"."id"
WHERE "districts"."type" = 'Public School District' AND "schools"."type" = 'Public School'
GROUP BY "districts"."id"
HAVING "Number of Schools" >= 5
ORDER BY "Number of Schools" DESC, "districts"."name" ASC
LIMIT 10;
