.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期失败：图书标题不能为空；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (900,NULL,'AI-BOOK-900',2024);
ROLLBACK;
