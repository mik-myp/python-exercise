-- dese/8：请在下方自行作答：
SELECT
  "districts"."name",
  "expenditures"."pupils"
FROM "expenditures"
JOIN "districts" ON "districts"."id" = "expenditures"."district_id";
