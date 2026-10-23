.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：允许一九零零年边界；末尾回滚，不保留测试数据。
INSERT INTO books VALUES (900,'测试书','AI-BOOK-900',1900);
ROLLBACK;
