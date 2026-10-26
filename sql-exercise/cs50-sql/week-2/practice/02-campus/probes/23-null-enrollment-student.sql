.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：组合主键中的学生编号不能为空；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (NULL,1,'2026-fall','enrolled');
ROLLBACK;
