.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：非空顾客邮箱不能重复；末尾回滚，不保留测试数据。
INSERT INTO customers VALUES (900,'测试顾客','lin.shop@example.test');
ROLLBACK;
