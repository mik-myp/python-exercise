-- moneyball/9：请在下方自行作答：
SELECT
  "teams"."name",
  ROUND(AVG("salaries"."salary"), 2) AS "average salary"
FROM "salaries"
JOIN "teams" ON "teams"."id" = "salaries"."team_id"
WHERE "teams"."year" = 2001
GROUP BY "teams"."name"
ORDER BY "average salary" ASC
LIMIT 5;