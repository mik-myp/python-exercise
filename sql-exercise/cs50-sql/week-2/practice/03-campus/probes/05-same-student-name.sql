.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同编号允许同名；末尾回滚，不保留测试数据。
INSERT INTO students VALUES (900,'S900','林青',NULL);
ROLLBACK;
