-- players/7：请在下方自行作答：
SELECT 
  COUNT(*)
FROM "players"
WHERE ("bats" = 'R' AND "throws" = 'L')
  OR ("bats" = 'L' AND "throws" = 'R');