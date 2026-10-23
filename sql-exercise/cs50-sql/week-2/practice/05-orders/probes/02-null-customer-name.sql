.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：顾客姓名不能为空；末尾回滚，不保留测试数据。
INSERT INTO customers VALUES (900,NULL,NULL);
ROLLBACK;
