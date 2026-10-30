-- players/4：请在下方自行作答：
SELECT 
  "first_name",
  "last_name"
FROM "players"
WHERE "birth_country" != 'USA'
ORDER BY "first_name" ASC, "last_name" ASC;