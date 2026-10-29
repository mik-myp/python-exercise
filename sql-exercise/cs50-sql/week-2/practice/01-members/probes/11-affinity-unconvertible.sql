.bail off
-- 观察探针：应成功，无错误。注意 'hello' 存成了什么，以及 CHECK 是否拦住它。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "members" ("id", "name", "credits") VALUES (90, 'Faye', 'hello');
SELECT "credits", typeof("credits") FROM "members" WHERE "id" = 90;
ROLLBACK;
