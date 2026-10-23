.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：图书的指定唯一编号不能为空；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (900,'测试书',NULL,2024);
ROLLBACK;
