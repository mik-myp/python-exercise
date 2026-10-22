SELECT "performances"."year", "performances"."HR"
FROM "performances"
WHERE "performances"."player_id" = (
  SELECT "players"."id"
  FROM "players"
  WHERE "first_name" = 'Ken' AND "last_name" = 'Griffey' AND "birth_year" = 1969
)
ORDER BY "performances"."year" DESC;