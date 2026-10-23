.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：相同学生与课程可以在另一个学期再次出现；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (4,1,'2026-fall','enrolled');
ROLLBACK;
