.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：选课状态只允许两个规定值；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,1,'2026-fall','waiting');
ROLLBACK;
