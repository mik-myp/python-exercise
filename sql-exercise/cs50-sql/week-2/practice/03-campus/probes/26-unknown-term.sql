.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：只允许规定的两个学期；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,1,'2027-spring','enrolled');
ROLLBACK;
