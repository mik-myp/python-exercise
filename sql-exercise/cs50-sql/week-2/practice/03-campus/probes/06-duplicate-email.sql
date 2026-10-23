.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：非空邮箱不能重复；末尾回滚，不保留测试数据。
INSERT INTO students VALUES (900,'S900','测试学生','lin.one@example.test');
ROLLBACK;
