.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：选课不能引用不存在的课程；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,999,'2026-fall','enrolled');
ROLLBACK;
