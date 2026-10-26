.bail off
-- 独立探针：应被约束拒绝，出现约束错误。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "members" ("id", "name", "email") VALUES (90, 'Faye', 'ada@example.com');
ROLLBACK;
