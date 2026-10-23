.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：显式空状态不会自动变成草稿；末尾回滚，不保留测试数据。
INSERT INTO orders (id,order_no,customer_id,status) VALUES (900,'O900',1,NULL);
ROLLBACK;
