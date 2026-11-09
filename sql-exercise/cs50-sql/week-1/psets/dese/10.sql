-- dese/10：请在下方自行作答：
SELECT
  "districts"."name",
  "expenditures"."per_pupil_expenditure"
FROM "expenditures"
JOIN "districts" ON "districts"."id" = "expenditures"."district_id"
WHERE "districts"."type" = 'Public School District'
ORDER BY "expenditures"."per_pupil_expenditure" DESC
LIMIT 10;