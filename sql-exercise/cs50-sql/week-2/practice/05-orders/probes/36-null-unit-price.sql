.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：成交单价不能为空；末尾回滚，不保留测试数据。
INSERT INTO order_items VALUES (6,1,1,NULL);
ROLLBACK;
