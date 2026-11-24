-- dese/7：请在下方自行作答：
SELECT
  "schools"."name"
FROM "schools"
WHERE "schools"."district_id" IN (
  SELECT 
    "districts"."id"
  FROM "districts"
  WHERE "districts"."name" = 'Cambridge'
);