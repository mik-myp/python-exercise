-- 演示重命名列
-- 在 mbta.db 中执行

-- 使用 RENAME COLUMN 修正列名的拼写错误
ALTER TABLE "swipes" RENAME COLUMN "ttpe" TO "type";
