.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：图书编号不能重复；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (1,'测试书','AI-BOOK-900',2024);
ROLLBACK;
