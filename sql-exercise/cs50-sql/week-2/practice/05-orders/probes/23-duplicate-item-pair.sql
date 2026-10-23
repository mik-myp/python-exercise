.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：同订单同商品不能通过换价格再写一行；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (1,1,1,900);
ROLLBACK;
