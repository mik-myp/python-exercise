.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：成交单价允许零分且可以不同于当前标价；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,1,0);
ROLLBACK;
