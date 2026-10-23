.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同顾客可同名，省略邮箱也允许多个空值；末尾回滚，不保留测试数据。
INSERT INTO customers (id,name) VALUES (900,'林青');
ROLLBACK;
