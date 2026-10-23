-- 演示事务的原子性
-- 使用 bank.db

-- 查看表结构，注意 CHECK 约束
.schema

-- 查看账户余额
SELECT * FROM "accounts";

-- 未将两次余额更新放入同一个显式事务
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
SELECT * FROM "accounts"; -- 此时查看会见到尚未配对完成的余额总额
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1;
SELECT * FROM "accounts"; -- 两次更新都结束后，总额恢复正确

-- 恢复余额
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 1;

-- 创建可成功提交的事务
-- 在事务进行到一半时，用另一终端查看数据库状态
BEGIN TRANSACTION;
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1;
COMMIT;

-- 未使用显式事务时尝试违反约束的更新
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1; -- 刻意触发 CHECK 错误；默认中止当前语句，不自动回滚整个事务

-- 手动恢复前一步增加的余额
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 2;

-- 创建应显式回滚的事务
BEGIN TRANSACTION;
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1; -- 刻意触发 CHECK 错误；默认中止当前语句，不自动回滚整个事务
ROLLBACK;
