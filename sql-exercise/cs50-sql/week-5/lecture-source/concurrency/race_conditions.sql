-- 演示竞态条件；按注释切换多个连接，不要整份顺序运行
-- 使用 bank.db

-- 连接 1
SELECT "balance" FROM "accounts" WHERE "id" = 3;

-- 连接 2
SELECT "balance" FROM "accounts" WHERE "id" = 3;

-- 连接 1
UPDATE "accounts" SET "balance" = "balance" + 30 WHERE "id" = 1;

-- 连接 2
UPDATE "accounts" SET "balance" = "balance" + 30 WHERE "id" = 1;

-- 连接 3
SELECT "balance" FROM "accounts" WHERE "id" = 1;
UPDATE "accounts" SET "balance" = "balance" - 30 WHERE "id" = 1;

-- 连接 1
UPDATE "accounts" SET "balance" = "balance" - 30 WHERE "id" = 3;

-- 连接 2
UPDATE "accounts" SET "balance" = "balance" - 30 WHERE "id" = 3;
