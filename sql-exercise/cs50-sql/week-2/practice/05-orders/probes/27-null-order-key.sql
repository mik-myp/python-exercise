.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：明细组合主键中的订单编号不能为空；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (NULL,1,1,100);
ROLLBACK;
