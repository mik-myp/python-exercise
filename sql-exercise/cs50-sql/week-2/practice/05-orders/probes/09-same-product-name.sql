.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同代码的商品可同名；末尾回滚，不保留测试数据。
INSERT INTO products VALUES (900,'P900','笔记本',100);
ROLLBACK;
