.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许九十九件的上边界；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,99,100);
ROLLBACK;
