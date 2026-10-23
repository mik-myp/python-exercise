.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：商品代码不能重复；末尾回滚，不保留测试数据。
INSERT INTO products VALUES (900,'P001','测试商品',100);
ROLLBACK;
