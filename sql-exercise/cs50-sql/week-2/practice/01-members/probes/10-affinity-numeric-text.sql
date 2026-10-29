.bail off
-- 观察探针：应成功，无错误。注意 SELECT 输出里 typeof 的结果。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "members" ("id", "name", "credits") VALUES (90, 'Faye', '25');
SELECT "credits", typeof("credits") FROM "members" WHERE "id" = 90;
ROLLBACK;
