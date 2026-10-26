.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：显式空状态不会采用默认值；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,1,'2026-fall',NULL);
ROLLBACK;
