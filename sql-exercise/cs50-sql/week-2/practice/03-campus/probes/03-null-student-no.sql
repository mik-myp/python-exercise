.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：学号不能为空；末尾回滚，不保留测试数据。
INSERT INTO students VALUES (900,NULL,'测试学生',NULL);
ROLLBACK;
