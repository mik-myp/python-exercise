.bail off
-- 独立探针：应被约束拒绝，出现约束错误。
-- 无论插入成功与否，最后回滚，不污染数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "instructors" ("id", "name", "office") VALUES (91, '测试甲', 'T101');
INSERT INTO "instructors" ("id", "name", "office") VALUES (92, '测试乙', 'T101');
ROLLBACK;
