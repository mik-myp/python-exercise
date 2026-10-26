.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：学生编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO students VALUES (1,'S900','测试学生',NULL);
ROLLBACK;
