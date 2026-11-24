-- moneyball/8：请在下方自行作答：
SELECT
  "salaries"."salary"
FROM "salaries"
WHERE "salaries"."player_id" IN (
  SELECT
    "performances"."player_id"
  FROM "performances"
  WHERE "performances"."HR" = (
    SELECT
      MAX("performances"."HR")
    FROM "performances"
    WHERE "performances"."year" = 2001
  ) 
    AND "performances"."year" = 2001
)
AND "salaries"."year" = 2001;