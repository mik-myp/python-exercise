-- 演示向表中添加列
-- 在 mbta.db 中执行

-- 向 swipes 表添加 ttpe 列（此处故意拼错，供下一步修正）
ALTER TABLE "swipes" ADD COLUMN "ttpe" TEXT;
