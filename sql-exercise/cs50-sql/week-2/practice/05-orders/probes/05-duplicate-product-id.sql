.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：商品编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO products VALUES (1,'P900','测试商品',100);
ROLLBACK;
