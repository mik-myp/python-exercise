.bail off
-- 对照探针：外键关闭时，同一插入会成功。注意 SELECT 输出里坏行已经写入。
-- 末尾回滚，不保留测试数据。
PRAGMA foreign_keys = OFF;
BEGIN;
INSERT INTO "enrollments" VALUES (999, 1, '2026-fall', 'enrolled');
SELECT * FROM "enrollments" WHERE "student_id" = 999;
ROLLBACK;
