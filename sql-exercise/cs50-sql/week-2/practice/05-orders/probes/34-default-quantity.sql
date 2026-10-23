.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：省略数量应采用合法的一件默认值；末尾回滚，不保留测试数据。
INSERT INTO order_items (order_id,product_id,unit_price_cents) VALUES (6,1,100);
ROLLBACK;
