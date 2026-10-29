.bail off
-- 独立探针：应成功，无错误。注意 SELECT 输出里的指派结果。
-- 末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "instructors" ("id", "name", "office") VALUES (91, '测试甲', 'T101');
UPDATE "courses" SET "instructor_id" = 91 WHERE "id" = 1;
SELECT "code", "instructor_id" FROM "courses" WHERE "id" = 1;
ROLLBACK;
