.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：顾客编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO customers VALUES (1,'测试顾客',NULL);
ROLLBACK;
