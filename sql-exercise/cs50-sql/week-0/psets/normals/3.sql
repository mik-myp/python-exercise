-- normals/3：请在下方自行作答：
SELECT
  "0m",
  "100m",
  "200m"
FROM "normals"
WHERE ("latitude" = 0.5 AND "longitude" = 60.5)
  OR ("latitude" = 42.5 AND "longitude" = -69.5)
  OR ("latitude" = 89.5 AND "longitude" = 94.5);