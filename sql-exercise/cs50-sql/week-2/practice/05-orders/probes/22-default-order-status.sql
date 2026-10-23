.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许省略状态与备注，且允许新订单无明细；末尾回滚，不保留测试数据。
INSERT INTO orders (id,order_no,customer_id) VALUES (900,'O900',1);
ROLLBACK;
