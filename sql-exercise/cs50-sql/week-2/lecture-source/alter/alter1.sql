-- 演示重命名表
-- 在 mbta.db 中执行

-- 将 visits 表重命名为 swipes（原注释中的 vists 是拼写错误）
ALTER TABLE "visits" RENAME TO "swipes";
