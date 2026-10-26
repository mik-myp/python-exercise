.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：学生姓名不能为空；末尾回滚，不保留测试数据。
INSERT INTO students VALUES (900,'S900',NULL,NULL);
ROLLBACK;
