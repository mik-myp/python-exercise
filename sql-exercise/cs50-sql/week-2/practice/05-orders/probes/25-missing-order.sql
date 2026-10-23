.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：明细不能引用不存在的订单；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (999,1,1,100);
ROLLBACK;
