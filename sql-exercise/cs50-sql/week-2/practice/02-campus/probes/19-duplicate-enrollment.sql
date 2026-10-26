.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：同学期同学生同课程不能重复，即使状态不同；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (1,1,'2026-fall','completed');
ROLLBACK;
