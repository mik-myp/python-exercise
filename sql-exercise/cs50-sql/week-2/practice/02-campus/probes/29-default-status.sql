.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：省略状态应使用在修默认值；末尾回滚，不保留测试数据。
INSERT INTO enrollments (student_id,course_id,term) VALUES (6,1,'2026-fall');
ROLLBACK;
