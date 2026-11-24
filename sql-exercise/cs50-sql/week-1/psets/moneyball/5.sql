-- moneyball/5：请在下方自行作答：


SELECT
  "teams"."name"
FROM "teams"
WHERE "teams"."id" IN (
  SELECT
    DISTINCT "performances"."team_id"
  FROM "performances"
  WHERE "performances"."player_id" = (
    SELECT 
      "players"."id"
    FROM "players"
    WHERE "players"."first_name" = 'Satchel'
      AND "players"."last_name" = 'Paige'
  )
);