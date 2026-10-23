.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：不同编号与不同藏书号的书可以同名；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (900,'山间来信','AI-BOOK-900',2024);
ROLLBACK;
