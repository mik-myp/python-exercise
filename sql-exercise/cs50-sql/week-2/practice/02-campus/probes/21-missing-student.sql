.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：选课不能引用不存在的学生；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (999,1,'2026-fall','enrolled');
ROLLBACK;
