.bail off
-- 独立探针：应成功，无错误。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "samples" ("id", "label", "as_integer") VALUES (90, 'text-in-integer', 'not-a-number');
ROLLBACK;
