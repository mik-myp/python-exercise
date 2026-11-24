-- moneyball/7：请在下方自行作答：
SELECT
  "players"."first_name",
  "players"."last_name"
FROM "players"
WHERE "players"."id" IN (
  SELECT
    "salaries"."player_id"
  FROM "salaries"
  WHERE "salaries"."salary" = (
    SELECT
      MAX("salaries"."salary")
    FROM "salaries"
  )
);