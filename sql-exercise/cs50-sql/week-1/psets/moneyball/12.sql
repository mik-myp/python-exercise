-- moneyball/12：请在下方自行作答：
SELECT
  "players"."first_name",
  "players"."last_name"
FROM "players"
WHERE "players"."id" IN (
  SELECT
    "players"."id"
  FROM "players"
  JOIN "salaries" ON "salaries"."player_id" = "players"."id"
  JOIN "performances" ON "performances"."player_id" = "players"."id"
    AND "performances"."year" = "salaries"."year"
    AND "performances"."H" > 0
  WHERE "salaries"."year" = 2001
  ORDER BY ("salaries"."salary" / "performances"."H") ASC
  LIMIT 10
)
  AND "players"."id" IN (
  SELECT
    "players"."id"
  FROM "players"
  JOIN "salaries" ON "salaries"."player_id" = "players"."id"
  JOIN "performances" ON "performances"."player_id" = "players"."id"
    AND "performances"."year" = "salaries"."year"
    AND "performances"."RBI" > 0
  WHERE "salaries"."year" = 2001
  ORDER BY ("salaries"."salary" / "performances"."RBI") ASC
  LIMIT 10
)
ORDER BY "players"."id" ASC;