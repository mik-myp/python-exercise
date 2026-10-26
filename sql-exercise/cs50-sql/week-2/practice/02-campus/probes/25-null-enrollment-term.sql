.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：组合主键中的学期不能为空；末尾回滚，不保留测试数据。
INSERT INTO enrollments VALUES (6,1,NULL,'enrolled');
ROLLBACK;
