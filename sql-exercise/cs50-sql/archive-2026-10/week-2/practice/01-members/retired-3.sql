-- 第 3 题：没有邮箱的会员
-- 请在下方自行作答：
SELECT
  "id",
  "name"
FROM "members"
WHERE "email" IS NULL;