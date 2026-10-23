.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：商品标价允许零分；末尾回滚，不保留测试数据。
INSERT INTO products VALUES (900,'P900','测试商品',0);
ROLLBACK;
