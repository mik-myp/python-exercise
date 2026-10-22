SELECT "players"."first_name", "players"."last_name"
FROM "salaries"
JOIN "players" ON "players"."id" = "salaries"."player_id"
WHERE "salaries"."salary" = (
  SELECT MAX("salary")
  FROM "salaries"
);