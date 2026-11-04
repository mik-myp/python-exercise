-- 第 4 题：可兑换的 plus 会员
-- 请在下方自行作答：
-- 请在下方自行作答：
SELECT
  "id",
  "name",
  "credits"
FROM "members"
WHERE "level" = 'plus' AND "credits" > 0
ORDER BY "credits" DESC;