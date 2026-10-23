.bail off
PRAGMA foreign_keys=ON;
BEGIN;
-- 预期成功：同一作者可在不同书中使用相同署名顺序；末尾回滚，不保留测试数据。
INSERT INTO book_authors VALUES (6,1,1);
ROLLBACK;
