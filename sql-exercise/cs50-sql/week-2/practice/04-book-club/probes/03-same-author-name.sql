.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同作者可以同名；末尾回滚，不保留测试数据。
INSERT INTO authors VALUES (900,'林青','CN',NULL);
ROLLBACK;
