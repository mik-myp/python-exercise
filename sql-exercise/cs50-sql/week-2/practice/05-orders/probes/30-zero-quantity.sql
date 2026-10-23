.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：数量下界为一，零不合法；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,0,100);
ROLLBACK;
