-- moneyball/9：请在下方自行作答：
SELECT
  "teams"."name",
  ROUND(AVG("salaries"."salary"), 2) AS "average salary"
FROM "salaries"
JOIN "teams" ON "teams"."id" = "salaries"."team_id"
WHERE "salaries"."year" = 2001
GROUP BY "teams"."id"
ORDER BY "average salary" ASC
LIMIT 5;