-- moneyball/12：请在下方自行作答：
SELECT
  "first_name",
  "last_name"
FROM (
  SELECT
    "first_name",
    "last_name",
    (SUM("salaries"."salary") / SUM("performances"."H")) AS "dollars per hit"
  FROM "players"
  JOIN "salaries" ON "salaries"."player_id" = "players"."id"
  JOIN "performances" ON "performances"."player_id" = "players"."id"
    AND "performances"."H" > 0
  WHERE "salaries"."year" = 2001
  ORDER BY "dollars per hit" ASC, "players"."first_name" ASC, "players"."last_name" ASC
  LIMIT 10
)
INTERSECT
SELECT
  "first_name",
  "last_name"
FROM (
  SELECT
    "first_name",
    "last_name",
    (SUM("salaries"."salary") / SUM("performances"."RBI")) AS "dollars per hit"
  FROM "players"
  JOIN "salaries" ON "salaries"."player_id" = "players"."id"
  JOIN "performances" ON "performances"."player_id" = "players"."id"
    AND "performances"."H" > 0
  WHERE "salaries"."year" = 2001
  ORDER BY "dollars per hit" ASC, "players"."first_name" ASC, "players"."last_name" ASC
  LIMIT 10
)