.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同订单可以买同一商品且成交价可以不同；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,1,777);
ROLLBACK;
