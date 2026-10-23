.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：订单不能引用不存在的顾客；末尾回滚，不保留测试数据。
INSERT INTO orders (id,order_no,customer_id) VALUES (900,'O900',999);
ROLLBACK;
