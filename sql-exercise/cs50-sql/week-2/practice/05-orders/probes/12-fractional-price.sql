.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：商品标价不能存小数分；末尾回滚，不保留测试数据。
INSERT INTO products VALUES (900,'P900','测试商品',1.5);
ROLLBACK;
