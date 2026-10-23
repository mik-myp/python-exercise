.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：数量必须存整数；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,1.5,100);
ROLLBACK;
