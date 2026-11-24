-- moneyball/2：请在下方自行作答：
SELECT
  "year",
  "salary"
FROM "salaries"
WHERE "player_id" = (
  SELECT
    "id"
  FROM "players"
  WHERE "first_name" = 'Cal'
    AND "last_name" = 'Ripken'
)
ORDER BY "year" DESC;