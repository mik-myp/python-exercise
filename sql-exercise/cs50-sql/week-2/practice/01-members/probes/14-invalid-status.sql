.bail off
-- 独立探针：应被 CHECK 拒绝；末尾回滚，不保留测试数据。
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO "members" ("id", "name", "status") VALUES (90, 'Faye', 'frozen');
ROLLBACK;
