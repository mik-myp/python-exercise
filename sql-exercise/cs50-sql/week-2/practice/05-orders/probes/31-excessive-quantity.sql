.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：数量不能超过九十九；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,100,100);
ROLLBACK;
