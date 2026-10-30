-- players/9：请在下方自行作答：
SELECT 
  "first_name",
  "last_name"
FROM "players"
WHERE "final_game" BETWEEN '2022-01-01' AND '2022-12-31'
ORDER BY "first_name" ASC, "last_name" ASC;