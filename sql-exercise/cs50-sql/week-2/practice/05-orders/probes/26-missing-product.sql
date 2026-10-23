.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：明细不能引用不存在的商品；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,999,1,100);
ROLLBACK;
