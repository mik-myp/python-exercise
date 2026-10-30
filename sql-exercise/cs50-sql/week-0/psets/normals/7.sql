-- normals/7：请在下方自行作答：
SELECT
  ROUND(AVG("0m"), 2) AS "Average Equator Ocean Surface Temperature"
FROM "normals"
WHERE "latitude" BETWEEN -0.5 AND 0.5;