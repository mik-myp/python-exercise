.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：省略年份时采用空值；末尾回滚，不保留测试数据。
INSERT INTO books (id,title,isbn) VALUES (900,'测试书','AI-BOOK-900');
ROLLBACK;
