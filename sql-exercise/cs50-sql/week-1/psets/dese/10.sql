SELECT "districts"."name", AVG("expenditures"."per_pupil_expenditure")
FROM "expenditures"
JOIN "districts" ON "districts"."id" = "expenditures"."district_id"
WHERE "districts"."type" = 'Public School District'
GROUP BY "districts"."id"
ORDER BY AVG("expenditures"."per_pupil_expenditure") DESC
LIMIT 10;