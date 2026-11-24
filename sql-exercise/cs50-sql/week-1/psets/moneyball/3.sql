-- moneyball/3：请在下方自行作答：
SELECT
  "performances"."year",
  "performances"."HR"
FROM "performances"
WHERE "performances"."player_id" = (
  SELECT 
    "players"."id"
  FROM "players"
  WHERE "players"."first_name" = 'Ken'
    AND "players"."last_name" = 'Griffey'
    AND "players"."birth_year" = 1969
)
ORDER BY "year" DESC;