.bail off
-- 独立探针：应成功，无错误。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "members" ("id", "name", "email") VALUES (90, 'Faye', NULL);
ROLLBACK;
