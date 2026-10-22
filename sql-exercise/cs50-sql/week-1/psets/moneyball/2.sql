SELECT "salaries"."year", "salaries"."salary"
FROM "salaries"
WHERE "salaries"."player_id" = (
  SELECT "players"."id"
  FROM "players"
  WHERE "first_name" = 'Cal' AND "last_name" = 'Ripken'
)
ORDER BY "salaries"."year" DESC;