-- moneyball/11：请在下方自行作答：
SELECT
  "players"."first_name",
  "players"."last_name",
  ("salaries"."salary" / "performances"."H") AS "dollars per hit"
FROM "players"
JOIN "salaries" ON "salaries"."player_id" = "players"."id"
JOIN "performances" ON "performances"."player_id" = "players"."id"
  AND "performances"."year" = "salaries"."year"
  AND "performances"."H" > 0
WHERE "salaries"."year" = 2001
ORDER BY "dollars per hit" ASC, "players"."first_name" ASC, "players"."last_name" ASC
LIMIT 10;