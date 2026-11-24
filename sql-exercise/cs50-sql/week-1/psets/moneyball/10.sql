-- moneyball/10：请在下方自行作答：
SELECT 
  *
FROM "players"
JOIN "salaries" ON "salaries"."player_id" = "players"."id"
JOIN "performances" ON "performances"."player_id" = "players"."id"
ORDER BY 
  "players"."id" ASC,
  "performances"."year" DESC,
  "performances"."HR" DESC,
  "salaries"."salary" DESC;